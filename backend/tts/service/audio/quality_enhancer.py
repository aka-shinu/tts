import numpy as np
from ...config.quality_constants import (
    TARGET_RMS,
    PEAK_NORMALIZATION_TARGET,
    HEADROOM_DB,
    TRANSITION_SMOOTHING_WINDOW_MS,
    AUDIO_SAMPLE_RATE,
    END_CLEAN_DURATION_MS,
)
from .wind_noise_remover import (
    remove_wind_noise,
    remove_dc_offset_median,
    apply_end_fade,
)


def normalize_audio(audio_array: np.ndarray) -> np.ndarray:
    """Normalize audio to target RMS level."""
    if len(audio_array) == 0:
        return audio_array
    
    rms = np.sqrt(np.mean(audio_array**2))
    if rms > 0:
        return audio_array * (TARGET_RMS / rms)
    return audio_array


def normalize_audio_peak(audio_array: np.ndarray, headroom_db: float = HEADROOM_DB) -> np.ndarray:
    """Normalize audio peak with headroom."""
    if len(audio_array) == 0:
        return audio_array
    
    max_val = np.max(np.abs(audio_array))
    if max_val > 0:
        target_peak = 10 ** (headroom_db / 20.0)
        if max_val > target_peak:
            return audio_array * (target_peak / max_val)
    return audio_array


def apply_peak_normalization(audio_array: np.ndarray, target_peak: float = PEAK_NORMALIZATION_TARGET) -> np.ndarray:
    """Normalize audio to target peak level."""
    if len(audio_array) == 0:
        return audio_array
    
    max_val = np.max(np.abs(audio_array))
    if max_val > 0:
        return audio_array * (target_peak / max_val)
    return audio_array


def smooth_transitions(audio_array: np.ndarray, window_ms: int = TRANSITION_SMOOTHING_WINDOW_MS, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """Smooth transitions between audio segments to prevent glitches."""
    if len(audio_array) < 100:
        return audio_array
    
    try:
        window_samples = int(window_ms * sample_rate / 1000)
        if window_samples < 2:
            return audio_array
        
        smoothed = audio_array.copy()
        
        fade_in_samples = min(window_samples, len(smoothed) // 10)
        if fade_in_samples > 1:
            fade_in = np.linspace(0, 1, fade_in_samples)
            smoothed[:fade_in_samples] *= fade_in
        
        fade_out_samples = min(window_samples, len(smoothed) // 10)
        if fade_out_samples > 1:
            fade_out = np.linspace(1, 0, fade_out_samples)
            smoothed[-fade_out_samples:] *= fade_out
        
        return smoothed.astype(np.float32)
    except Exception as e:
        print(f"Warning: Transition smoothing failed: {e}")
        return audio_array


def clean_audio_end(
    audio_array: np.ndarray,
    end_duration_ms: int = END_CLEAN_DURATION_MS,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    lowpass_cutoff_hz: float = 6000.0
) -> np.ndarray:
    """
    Clean the end of audio to remove artifacts and noise.
    
    Args:
        audio_array: Audio array to clean
        end_duration_ms: Duration of the end region to clean in milliseconds
        sample_rate: Sample rate of the audio
        lowpass_cutoff_hz: Low-pass filter cutoff frequency in Hz.
                          Lower values (e.g., 2000-3000) are more aggressive
                          and better for removing context drift artifacts.
                          Default 6000 Hz for normal cleaning.
    
    Returns:
        Cleaned audio array
    """
    if len(audio_array) < 100:
        return audio_array
    
    try:
        from scipy import signal
        from scipy.fft import fft, ifft
        
        end_samples = int(end_duration_ms * sample_rate / 1000)
        if end_samples > len(audio_array) // 2:
            end_samples = len(audio_array) // 2
        
        if end_samples < 100:
            return audio_array
        
        cleaned = audio_array.copy()
        end_region = cleaned[-end_samples:].copy()
        
        end_region = remove_wind_noise(end_region, sample_rate)
        
        # Apply low-pass filter with configurable cutoff
        # Lower cutoff (2-3kHz) is more aggressive and better for context drift artifacts
        nyquist = sample_rate / 2
        cutoff = min(lowpass_cutoff_hz, nyquist * 0.95)  # Ensure below Nyquist
        sos = signal.butter(8, cutoff, btype='low', fs=sample_rate, output='sos')
        end_region = signal.sosfilt(sos, end_region)
        
        # Additional frequency-domain filtering for high frequencies
        fft_audio = fft(end_region)
        freqs = np.fft.fftfreq(len(end_region), 1/sample_rate)
        
        # Apply more aggressive filtering if using lower cutoff (for context drift)
        if lowpass_cutoff_hz < 4000:
            # Very aggressive filtering for context drift artifacts
            mask_cutoff = np.abs(freqs) > lowpass_cutoff_hz
            fft_audio[mask_cutoff] *= 0.1  # Heavily attenuate above cutoff
            
            mask_2x_cutoff = np.abs(freqs) > (lowpass_cutoff_hz * 2)
            fft_audio[mask_2x_cutoff] *= 0.01  # Almost completely remove
        else:
            # Standard filtering
            mask_6khz = np.abs(freqs) > 6000
            fft_audio[mask_6khz] *= 0.2
            
            mask_8khz = np.abs(freqs) > 8000
            fft_audio[mask_8khz] *= 0.05
        
        end_region = np.real(ifft(fft_audio))
        
        end_region = remove_dc_offset_median(end_region, sample_rate)
        end_region = apply_end_fade(end_region, sample_rate)
        
        cleaned[-end_samples:] = end_region
        
        return cleaned.astype(np.float32)
    except Exception as e:
        print(f"Warning: End cleaning failed: {e}")
        return audio_array


def remove_context_drift_artifact(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Remove context drift artifacts (huzz/gzz sounds) from the end of audio using Zero-Crossing Rate (ZCR) detection.
    
    Context drift artifacts occur when TTS models lose focus at the end of long generations,
    producing random noise bursts. This function detects and removes them.
    
    Human voice: Low ZCR (smooth waves, low frequency)
    Glitch/Static/Context Drift: High ZCR (jagged, chaotic, high frequency)
    
    Args:
        audio_array: Audio array to process
        sample_rate: Sample rate of the audio
        
    Returns:
        Audio array with context drift artifacts removed from the end
    """
    if len(audio_array) < 200:  # Need minimum samples for analysis
        return audio_array
    
    # Check the last portion of audio (last 200ms or 20% of audio, whichever is smaller)
    check_duration_ms = 200
    check_samples = min(int(check_duration_ms * sample_rate / 1000), len(audio_array) // 5, len(audio_array))
    
    if check_samples < 50:  # Need minimum samples
        return audio_array
    
    # Get the end region to analyze
    end_region = audio_array[-check_samples:].copy()
    
    # Calculate Zero-Crossing Rate (ZCR)
    # ZCR = number of zero crossings per second
    # High ZCR = high frequency noise/glitch/context drift
    # Low ZCR = smooth signal (human voice)
    
    # Count zero crossings in the end region
    # A zero crossing occurs when the sign changes
    sign_changes = np.diff(np.sign(end_region))
    zero_crossings = np.sum(np.abs(sign_changes) > 0)
    
    # Calculate ZCR (crossings per second)
    duration_seconds = len(end_region) / sample_rate
    zcr = zero_crossings / duration_seconds if duration_seconds > 0 else 0
    
    # Human voice typically has ZCR < 2000 Hz
    # Glitch/static/context drift typically has ZCR > 5000 Hz
    # Use a threshold around 3000-4000 Hz to be safe
    zcr_threshold = 3000  # Hz
    
    # Also check RMS to ensure it's actually loud enough to be a problem
    rms = np.sqrt(np.mean(end_region**2))
    rms_threshold = 0.01  # Minimum RMS to consider it a glitch (not just silence)
    
    if zcr > zcr_threshold and rms > rms_threshold:
        # High ZCR + high volume = context drift artifact, not human voice
        # Remove or heavily filter this region
        
        # Calculate how much to remove (start from where ZCR becomes high)
        # Use a sliding window to find where the artifact starts
        window_size = min(100, check_samples // 4)
        if window_size > 10:
            # Find the point where ZCR spikes
            artifact_start_idx = len(audio_array) - check_samples
            
            # Check windows from the end backwards
            for i in range(check_samples - window_size, 0, -window_size // 2):
                window = audio_array[-(i + window_size):-i] if i > 0 else audio_array[-(i + window_size):]
                if len(window) < 10:
                    break
                
                # Calculate ZCR for this window
                sign_changes = np.diff(np.sign(window))
                window_zcr = (np.sum(np.abs(sign_changes) > 0) / (len(window) / sample_rate)) if len(window) > 0 else 0
                window_rms = np.sqrt(np.mean(window**2))
                
                if window_zcr > zcr_threshold and window_rms > rms_threshold:
                    artifact_start_idx = len(audio_array) - (i + window_size)
                else:
                    # Found the boundary - artifact starts here
                    break
            
            # Remove or heavily filter the artifact region
            # Instead of removing, apply aggressive low-pass filtering to remove high frequencies
            try:
                from scipy import signal
                
                # Apply very aggressive low-pass filter (2kHz cutoff) to remove high-frequency context drift
                nyquist = sample_rate / 2
                cutoff = 2000  # Very low cutoff to remove high-frequency static/context drift
                if cutoff < nyquist:
                    sos = signal.butter(8, cutoff, btype='low', fs=sample_rate, output='sos')
                    
                    # Filter the artifact region
                    artifact_region = audio_array[artifact_start_idx:].copy()
                    if len(artifact_region) > 0:
                        filtered = signal.sosfilt(sos, artifact_region)
                        
                        # Apply a fade-out to the filtered region to smooth the transition
                        fade_samples = min(50, len(filtered))
                        if fade_samples > 1:
                            fade_out = np.linspace(1.0, 0.0, fade_samples)
                            filtered[-fade_samples:] *= fade_out
                        
                        # Replace the artifact region with filtered version
                        audio_array = np.concatenate([
                            audio_array[:artifact_start_idx],
                            filtered
                        ])
                        
                        print(f"[TTS] Removed context drift artifact: ZCR={zcr:.0f}Hz (threshold={zcr_threshold}Hz), RMS={rms:.4f}")
            except Exception as e:
                print(f"Warning: Could not filter context drift artifact: {e}")
                # Fallback: just fade out the problematic region
                fade_samples = min(check_samples, len(audio_array))
                if fade_samples > 1:
                    fade_out = np.linspace(1.0, 0.0, fade_samples)
                    audio_array[-fade_samples:] *= fade_out
    
    return audio_array


def trim_trailing_silence(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE, top_db: float = 35.0) -> np.ndarray:
    """
    Aggressively trim trailing silence and noise from audio using librosa.
    Useful for removing context drift artifacts that are quieter than main speech.
    
    Args:
        audio_array: Audio array to trim
        sample_rate: Sample rate of the audio
        top_db: Threshold in dB below peak to trim (higher = more aggressive)
        
    Returns:
        Trimmed audio array
    """
    if len(audio_array) == 0:
        return audio_array
    
    try:
        import librosa
        
        # Trim silence from the end
        # top_db=35 means remove anything 35dB below the peak
        # This catches context drift artifacts that are quieter than speech
        trimmed, _ = librosa.effects.trim(audio_array, top_db=top_db)
        
        return trimmed.astype(np.float32)
    except ImportError:
        print("Warning: librosa not available, skipping aggressive trim")
        return audio_array
    except Exception as e:
        print(f"Warning: Could not trim trailing silence: {e}")
        return audio_array


def enhance_audio_quality(audio_array: np.ndarray, apply_normalization: bool = True) -> np.ndarray:
    """
    Apply quality enhancements to audio with consistent normalization.
    
    Args:
        audio_array: Audio array to enhance
        apply_normalization: Whether to apply peak normalization
        
    Returns:
        Enhanced audio array
    """
    if len(audio_array) == 0:
        return audio_array
    
    enhanced = audio_array.copy()
    
    enhanced = clean_audio_end(enhanced)
    
    rms = np.sqrt(np.mean(enhanced**2))
    if rms > 0:
        enhanced = normalize_audio(enhanced)
    
    if apply_normalization:
        enhanced = apply_peak_normalization(enhanced)
    
    return enhanced.astype(np.float32)

