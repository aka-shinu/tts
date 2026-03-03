from typing import Dict, Any, Optional
import numpy as np
import torch
import os
import sys
import importlib.util
import warnings
from ...config.inference_constants import (
    TTS_DIFFUSION_STEPS,
    TTS_EMBEDDING_SCALE,
    TTS_ALPHA,
    TTS_BETA,
)
from ...config.quality_constants import AUDIO_SAMPLE_RATE, LAST_PHONEME_EXTRA_FRAMES
from .diffusion_handler import create_sampler, run_diffusion
from ..audio.wind_noise_remover import remove_wind_noise


def generate_audio_from_features(
    tts_model: Any,
    tokens: torch.Tensor,
    input_lengths: torch.Tensor,
    text_mask: torch.Tensor,
    t_en: torch.Tensor,
    bert_dur: torch.Tensor,
    d_en: torch.Tensor,
    ref: torch.Tensor,
    s: torch.Tensor,
    length_ratio: float,
    device: torch.device,
    seed: int,
    emotion_data: Dict[str, float] = None
) -> np.ndarray:
    """
    Generate audio from processed text features using StyleTTS2.
    
    Args:
        tts_model: StyleTTS2 model
        tokens: Tokenized text
        input_lengths: Input lengths tensor
        text_mask: Text mask tensor
        t_en: Text encoder output
        bert_dur: BERT duration features
        d_en: BERT encoder output
        ref: Reference style (blended)
        s: Style embedding (blended)
        length_ratio: Length ratio for duration prediction
        device: PyTorch device
        seed: Random seed
        
    Returns:
        Audio array as numpy array
    """
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    import random
    random.seed(seed)
    np.random.seed(seed)
    
    warnings.filterwarnings('ignore', category=UserWarning)
    
    d = tts_model.predictor.text_encoder(d_en, s, input_lengths, text_mask)
    x, _ = tts_model.predictor.lstm(d)
    duration = tts_model.predictor.duration_proj(x)
    duration = torch.sigmoid(duration).sum(axis=-1)
    pred_dur = torch.round(duration.squeeze() * length_ratio).clamp(min=1)
    # Optionally add extra frames to last phoneme (configurable via LAST_PHONEME_EXTRA_FRAMES)
    # Original StyleTTS2 uses 5 frames to prevent cut-offs, but this causes artifacts.
    # We default to 0 and rely on improved end processing. Set to 1-2 if last phonemes get cut off.
    if LAST_PHONEME_EXTRA_FRAMES > 0:
        pred_dur[-1] += LAST_PHONEME_EXTRA_FRAMES
    
    dur_sum = int(pred_dur.sum().data)
    pred_aln_trg = torch.zeros(input_lengths.item(), dur_sum).to(device)
    c_frame = 0
    for i in range(pred_aln_trg.size(0)):
        frame_end = c_frame + int(pred_dur[i].data)
        if frame_end <= dur_sum:
            pred_aln_trg[i, c_frame:frame_end] = 1
        c_frame = frame_end
    
    en = (d.transpose(-1, -2) @ pred_aln_trg.unsqueeze(0).to(device))
    F0_pred, N_pred = tts_model.predictor.F0Ntrain(en, s)
    
    if emotion_data is not None:
        confidence = emotion_data.get("confidence", 0.0)
        warmth = emotion_data.get("warmth", 0.0)
        empathy = emotion_data.get("empathy", 0.0)
        emphasis = emotion_data.get("emphasis", 0.0)
        concern = emotion_data.get("concern", 0.0)
        
        total_positive = confidence + warmth + empathy + emphasis
        
        if total_positive > 0.1:
            pitch_scale = 1.0 + (confidence * 0.08) + (warmth * 0.06) + (emphasis * 0.04)
            if concern > 0.2:
                pitch_scale *= (1.0 - concern * 0.05)
            
            pitch_scale = max(0.9, min(1.15, pitch_scale))
            F0_pred = F0_pred * pitch_scale
    
    try:
        t_en_aligned = t_en @ pred_aln_trg.unsqueeze(0).to(device)
    except RuntimeError as e:
        print(f"Dimension mismatch, using transpose approach: {e}")
        t_en_aligned = (t_en.transpose(1, 2) @ pred_aln_trg).transpose(1, 2).to(device)
    
    decoder_ref = ref.squeeze().unsqueeze(0)
    
    out = tts_model.decoder(
        t_en_aligned,
        F0_pred,
        N_pred,
        decoder_ref
    )
    
    audio = out.squeeze().cpu().numpy()
    audio = np.nan_to_num(audio, nan=0.0, posinf=1.0, neginf=-1.0)
    audio = np.clip(audio, -1.0, 1.0)
    
    if len(audio) > 0:
        from scipy import signal
        
        # Process the end region to remove high-frequency artifacts ("hzz" sound)
        # For long audio, use a larger end region to catch artifacts better
        audio_duration_sec = len(audio) / AUDIO_SAMPLE_RATE
        if audio_duration_sec > 5.0:  # Long audio (> 5 seconds)
            # Use 20% of audio or 500ms, whichever is smaller
            end_samples = min(int(0.2 * len(audio)), int(0.5 * AUDIO_SAMPLE_RATE))
        else:
            # Shorter audio: use 15% or 200ms minimum
            end_samples = max(int(0.2 * AUDIO_SAMPLE_RATE), len(audio) // 7)
        end_samples = min(end_samples, len(audio))
        
        if end_samples > 0 and len(audio) > end_samples:
            end_region = audio[-end_samples:].copy()
            
            # Step 1: Remove DC offset first to prevent clicks
            dc_offset = np.mean(end_region)
            end_region = end_region - dc_offset
            
            # Step 2: Apply frequency-selective filtering to remove artifacts while preserving sibilants
            # Sibilants ("s", "sh", "z") have important content in 4-8kHz range
            # Artifacts ("hzz") are typically 8kHz+ chaotic noise
            # Use gentler low-pass (5-6kHz) with lower order to preserve speech while removing artifacts
            nyquist = AUDIO_SAMPLE_RATE / 2
            if audio_duration_sec > 5.0:
                cutoff_freq = 5500  # 5.5kHz for long audio - preserves sibilants, removes artifacts
            else:
                cutoff_freq = 6000  # 6kHz for shorter audio - preserves sibilants better
            if cutoff_freq < nyquist:
                # Use lower order filter (4) for gentler rolloff that preserves sibilant frequencies
                sos = signal.butter(4, cutoff_freq, btype='low', fs=AUDIO_SAMPLE_RATE, output='sos')
                end_region = signal.sosfilt(sos, end_region)
            
            # Step 3: Detect and remove artifact tail while preserving sibilants
            # Sibilants have structured high-frequency content with moderate amplitude
            # Artifacts have chaotic high-frequency noise with low amplitude
            # Scan backwards from the end to find where real speech ends
            window_size = int(0.01 * AUDIO_SAMPLE_RATE)  # 10ms windows
            scan_depth = int(0.4 * AUDIO_SAMPLE_RATE) if audio_duration_sec > 5.0 else int(0.3 * AUDIO_SAMPLE_RATE)
            
            cut_idx = len(end_region)
            speech_end_detected = False
            
            for i in range(len(end_region) - window_size, max(0, len(end_region) - scan_depth), -window_size):
                window = end_region[i:i + window_size]
                window_max = np.max(np.abs(window))
                window_rms = np.sqrt(np.mean(window ** 2))
                
                # Check if this window contains speech or artifact
                # First, check frequency content to distinguish sibilants from artifacts
                try:
                    fft_window = np.fft.rfft(window * np.hanning(len(window)))
                    power = np.abs(fft_window) ** 2
                    freqs = np.fft.rfftfreq(len(window), 1/AUDIO_SAMPLE_RATE)
                    
                    # Sibilant frequencies: 4-8kHz (structured, speech-like)
                    # Artifact frequencies: 8kHz+ (chaotic, noise-like)
                    sibilant_band = (freqs >= 4000) & (freqs < 8000)
                    artifact_band = (freqs >= 8000) & (freqs < min(12000, nyquist - 1000))
                    speech_band = (freqs >= 200) & (freqs < 4000)
                    
                    sibilant_power = np.sum(power[sibilant_band]) if np.sum(sibilant_band) > 0 else 0
                    artifact_power = np.sum(power[artifact_band]) if np.sum(artifact_band) > 0 else 0
                    speech_power = np.sum(power[speech_band]) if np.sum(speech_band) > 0 else 0
                    
                    # Calculate zero-crossing rate for chaos detection
                    zero_crossings = np.sum(np.diff(np.signbit(window)) != 0)
                    zcr = zero_crossings / len(window) * AUDIO_SAMPLE_RATE
                    
                    # Determine if this is likely a sibilant (speech) or artifact
                    # Very conservative detection to avoid cutting legitimate speech
                    is_sibilant = (sibilant_power > 0 and speech_power > 0 and 
                                  sibilant_power / (speech_power + 1e-10) > 0.15 and
                                  window_max > 0.05)  # Sibilants have moderate amplitude
                    
                    # Much more conservative artifact detection - only very clear artifacts
                    is_artifact = (window_max < 0.06 and window_rms < 0.025 and
                                  artifact_power > sibilant_power * 3.0 and
                                  zcr > 2500)  # Artifacts are VERY chaotic high-freq noise
                    
                    # If we detect clear speech/sibilant, mark speech end point
                    if (window_max > 0.12 or window_rms > 0.04) and not is_artifact:
                        if not speech_end_detected:
                            # This is where actual speech ends, artifacts come after
                            speech_end_detected = True
                            # Don't cut here, speech is still active
                        continue
                    
                    # If we detect artifact after speech has ended
                    if speech_end_detected and is_artifact:
                        cut_idx = i
                        break
                    
                    # Fallback: VERY quiet section after clear speech MIGHT be artifact
                    # But be very conservative - only cut if extremely quiet
                    if window_max < 0.05 and window_rms < 0.02:  # Much more conservative
                        before_start = max(0, i - window_size * 5)
                        before_region = end_region[before_start:i]
                        if len(before_region) > 0:
                            before_max = np.max(np.abs(before_region))
                            if before_max > 0.20:  # Require stronger speech before
                                # Very quiet after strong speech might be artifact
                                cut_idx = i
                                break
                except:
                    # If frequency analysis fails, use simple amplitude-based detection
                    # Very conservative to avoid cutting speech
                    if window_max < 0.05 and window_rms < 0.02:  # Much more conservative
                        before_start = max(0, i - window_size * 5)
                        before_region = end_region[before_start:i]
                        if len(before_region) > 0:
                            before_max = np.max(np.abs(before_region))
                            if before_max > 0.20:  # Require stronger speech before
                                cut_idx = i
                                break
            
            # Remove detected artifact tail
            # SAFETY CHECK: Only remove if it's a reasonable amount to avoid cutting legitimate speech
            if cut_idx < len(end_region):
                cut_length = len(end_region) - cut_idx
                max_cut_ms = 200  # Maximum 200ms removal for safety
                max_cut_samples = int((max_cut_ms / 1000) * AUDIO_SAMPLE_RATE)
                
                if cut_length <= max_cut_samples:
                    end_region = end_region[:cut_idx]
                else:
                    # Too much to remove - likely cutting speech, be conservative
                    conservative_cut = min(max_cut_samples, int(0.05 * AUDIO_SAMPLE_RATE))  # Max 50ms
                    if conservative_cut > 0:
                        end_region = end_region[:-conservative_cut]
            
            # Step 4: Apply smooth fade-out only after speech has actually ended
            # Detect where speech naturally ends before applying fade
            # Use shorter fade (15-20ms) to avoid cutting off sibilants
            fade_samples = min(int(0.02 * AUDIO_SAMPLE_RATE), len(end_region))  # 20ms fade (shorter)
            
            if fade_samples > 0 and len(end_region) > fade_samples:
                # Find where speech actually ends by checking energy
                # Look for the last point with significant energy before applying fade
                energy_window = int(0.01 * AUDIO_SAMPLE_RATE)  # 10ms windows for energy detection
                speech_end_idx = len(end_region)
                
                for check_idx in range(len(end_region) - fade_samples, max(0, len(end_region) - int(0.1 * AUDIO_SAMPLE_RATE)), -energy_window):
                    check_window = end_region[check_idx:check_idx + energy_window]
                    check_energy = np.sqrt(np.mean(check_window ** 2))
                    check_max = np.max(np.abs(check_window))
                    
                    # If we find significant energy, speech is still active here
                    if check_energy > 0.04 or check_max > 0.12:
                        speech_end_idx = check_idx + energy_window
                        break
                
                # Only apply fade starting from where speech actually ends
                fade_start = max(speech_end_idx, len(end_region) - fade_samples)
                fade_length = len(end_region) - fade_start
                
                if fade_length > 0 and fade_length <= len(end_region):
                    fade_curve = np.hanning(2 * fade_length)[fade_length:]  # Smooth fade to zero
                    end_region[fade_start:] *= fade_curve
            
            # Replace the end region with cleaned version
            # If we cut the artifact, we need to remove that portion from the original audio
            if len(end_region) < end_samples:
                # Remove the artifact portion from original audio, then append cleaned region
                original_end_start = len(audio) - end_samples
                audio = np.concatenate([audio[:original_end_start], end_region])
            else:
                # Just replace the end region
                audio[-len(end_region):] = end_region
    
    from ...config.quality_constants import MIN_AUDIO_RMS, MAX_AUDIO_RMS, MIN_AUDIO_PEAK
    
    if len(audio) > 0:
        rms = np.sqrt(np.mean(audio**2))
        max_val = np.max(np.abs(audio))
        
        if rms < MIN_AUDIO_RMS or rms > MAX_AUDIO_RMS:
            return np.array([], dtype=np.float32)
        
        if max_val < MIN_AUDIO_PEAK:
            return np.array([], dtype=np.float32)
    
    return audio.astype(np.float32)

