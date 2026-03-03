from typing import Dict, Any, Optional
import torch
import os
import sys
import numpy as np
from ...config.quality_constants import (
    AUDIO_SAMPLE_RATE,
    HIGH_PASS_CUTOFF_HZ,
    BUTTER_FILTER_ORDER,
    REFERENCE_AUDIO_TRIM_TOP_DB,
)


def compute_reference_style(audio_path: str, models_dict: Dict[str, Any]) -> Optional[torch.Tensor]:
    """
    Compute reference style from audio file for LibriTTS.
    Returns a 256-dim tensor: [style_encoder_output (128) + predictor_encoder_output (128)]
    """
    if not os.path.exists(audio_path):
        return None
    
    try:
        import soundfile as sf
        import librosa
        
        tts_model = models_dict["tts_model"]
        device = models_dict["device"]
        
        if isinstance(tts_model, dict):
            style_encoder = tts_model.get("style_encoder")
            predictor_encoder = tts_model.get("predictor_encoder")
        else:
            style_encoder = getattr(tts_model, "style_encoder", None)
            predictor_encoder = getattr(tts_model, "predictor_encoder", None)
        
        if style_encoder is None or predictor_encoder is None:
            return None
        
        wave, sr = librosa.load(audio_path, sr=AUDIO_SAMPLE_RATE)
        audio, index = librosa.effects.trim(wave, top_db=REFERENCE_AUDIO_TRIM_TOP_DB)
        
        if sr != AUDIO_SAMPLE_RATE:
            audio = librosa.resample(audio, sr, AUDIO_SAMPLE_RATE)
        
        try:
            from scipy import signal
            nyquist = AUDIO_SAMPLE_RATE / 2
            b, a = signal.butter(BUTTER_FILTER_ORDER, HIGH_PASS_CUTOFF_HZ / nyquist, btype='high')
            audio = signal.filtfilt(b, a, audio)
        except Exception as e:
            print(f"Warning: Could not apply noise reduction to reference audio: {e}")
        
        # Ensure audio is contiguous and copy to avoid negative stride issues
        # This fixes the "negative strides not supported" error with torch.from_numpy
        audio = np.ascontiguousarray(audio.copy())
        
        styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
        if os.path.exists(styletts_dir):
            sys.path.insert(0, styletts_dir)
        
        import torchaudio
        to_mel = torchaudio.transforms.MelSpectrogram(
            n_mels=80, n_fft=2048, win_length=1200, hop_length=300
        )
        mean, std = -4, 4
        
        wave_tensor = torch.from_numpy(audio).float()
        mel_tensor = to_mel(wave_tensor)
        mel_tensor = (torch.log(1e-5 + mel_tensor.unsqueeze(0)) - mean) / std
        mel_tensor = mel_tensor.to(device)
        
        with torch.no_grad():
            ref_s = style_encoder(mel_tensor.unsqueeze(1))
            ref_p = predictor_encoder(mel_tensor.unsqueeze(1))
            ref_combined = torch.cat([ref_s, ref_p], dim=1)
        
        return ref_combined
    except Exception as e:
        print(f"Error computing reference style from audio: {e}")
        import traceback
        traceback.print_exc()
        return None


def extract_style_embedding(audio_path: str, models_dict: Dict[str, Any]) -> Optional[torch.Tensor]:
    if not os.path.exists(audio_path):
        return None
    
    try:
        styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
        if os.path.exists(styletts_dir):
            sys.path.insert(0, styletts_dir)
        
        from Utils.ASR.models import ASR
        import soundfile as sf
        import numpy as np
        
        ASR_models = models_dict["ASR_models"]
        device = models_dict["device"]
        
        audio, sr = sf.read(audio_path)
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)
        
        if sr != 16000:
            from scipy import signal
            audio = signal.resample(audio, int(len(audio) * 16000 / sr))
        
        audio_tensor = torch.FloatTensor(audio).unsqueeze(0).to(device)
        
        with torch.no_grad():
            style_embedding = ASR_models["style_encoder"](audio_tensor)
        
        return style_embedding
    except Exception as e:
        print(f"Error extracting style embedding: {e}")
        return None


def extract_libritts_speaker_embedding(speaker_id: int, models_dict: Dict[str, Any]) -> Optional[torch.Tensor]:
    try:
        tts_model = models_dict["tts_model"]
        device = models_dict["device"]
        
        if "speaker_embedding" not in tts_model:
            return None
        
        speaker_embedding = tts_model["speaker_embedding"](torch.LongTensor([speaker_id]).to(device))
        
        return speaker_embedding
    except Exception as e:
        print(f"Error extracting LibriTTS speaker embedding: {e}")
        return None

