from typing import Optional, Dict
import numpy as np
import soundfile as sf
import base64
from io import BytesIO
from ..config.audio_constants import (
    AUDIO_SAMPLE_RATE,
    AUDIO_CHANNELS,
    AUDIO_FORMAT
)
from ..config.quality_constants import (
    TARGET_RMS,
    PEAK_NORMALIZATION_TARGET,
    HEADROOM_DB,
    CLICK_DETECTION_THRESHOLD,
    SOFT_LIMITING_THRESHOLD,
    TRANSITION_SMOOTHING_WINDOW_MS,
)


def audio_to_wav_bytes(audio_array: np.ndarray) -> bytes:
    """
    Convert audio numpy array to WAV format bytes.
    
    Args:
        audio_array: Audio data as numpy array
        
    Returns:
        WAV file as bytes
    """
    buffer = BytesIO()
    sf.write(
        buffer,
        audio_array,
        AUDIO_SAMPLE_RATE,
        format=AUDIO_FORMAT,
        subtype="PCM_16"
    )
    buffer.seek(0)
    return buffer.read()


def audio_to_base64(audio_array: np.ndarray) -> str:
    """
    Convert audio numpy array to base64-encoded WAV string.
    
    Args:
        audio_array: Audio data as numpy array
        
    Returns:
        Base64-encoded WAV string
    """
    wav_bytes = audio_to_wav_bytes(audio_array)
    return base64.b64encode(wav_bytes).decode("utf-8")


def chunk_audio(
    audio_array: np.ndarray,
    chunk_duration_ms: int = 1000
) -> list[np.ndarray]:
    """
    Split audio array into chunks of specified duration.
    
    Args:
        audio_array: Audio data as numpy array
        chunk_duration_ms: Duration of each chunk in milliseconds
        
    Returns:
        List of audio chunks as numpy arrays
    """
    samples_per_chunk = int(AUDIO_SAMPLE_RATE * chunk_duration_ms / 1000)
    chunks = []
    
    for i in range(0, len(audio_array), samples_per_chunk):
        chunk = audio_array[i:i + samples_per_chunk]
        if len(chunk) > 0:
            chunks.append(chunk)
    
    return chunks


def ensure_mono(audio_array: np.ndarray) -> np.ndarray:
    """
    Ensure audio is mono (single channel).
    
    Args:
        audio_array: Audio data as numpy array
        
    Returns:
        Mono audio array
    """
    if len(audio_array.shape) > 1:
        return np.mean(audio_array, axis=1)
    return audio_array


def normalize_audio(audio_array: np.ndarray) -> np.ndarray:
    """Normalize audio to target RMS level."""
    from .audio.quality_enhancer import normalize_audio as _normalize_audio
    return _normalize_audio(audio_array)


def normalize_audio_peak(audio_array: np.ndarray, headroom_db: float = HEADROOM_DB) -> np.ndarray:
    """Normalize audio peak with headroom."""
    from .audio.quality_enhancer import normalize_audio_peak as _normalize_audio_peak
    return _normalize_audio_peak(audio_array, headroom_db)


def apply_fade_out(audio_array: np.ndarray, duration_ms: int) -> np.ndarray:
    if len(audio_array) == 0:
        return audio_array
    
    fade_samples = int(duration_ms * AUDIO_SAMPLE_RATE / 1000)
    if fade_samples == 0:
        return audio_array
    
    fade_start_index = max(0, len(audio_array) - fade_samples)
    fade_out_curve = np.linspace(1.0, 0.0, len(audio_array) - fade_start_index)
    audio_array[fade_start_index:] *= fade_out_curve
    return audio_array


def apply_peak_normalization(audio_array: np.ndarray, target_peak: float = PEAK_NORMALIZATION_TARGET) -> np.ndarray:
    """Normalize audio to target peak level."""
    from .audio.quality_enhancer import apply_peak_normalization as _apply_peak_normalization
    return _apply_peak_normalization(audio_array, target_peak)


def enhance_audio(audio_array: np.ndarray, prosody_data: Dict) -> np.ndarray:
    from .audio.audio_enhancer import enhance_naturalness
    return enhance_naturalness(audio_array, prosody_data)


def clean_audio_artifacts(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Comprehensive audio cleaning pipeline.
    Now uses minimal processing philosophy for better quality.
    """
    from .audio.enhanced_quality import minimal_cleanup, intelligent_click_removal
    
    if len(audio_array) == 0:
        return audio_array
    
    # Use the new minimal cleanup approach instead of cascaded filters
    # This preserves more audio quality while removing actual artifacts
    cleaned = audio_array.copy()
    
    # Minimal cleanup: DC offset removal and gentle high-pass
    cleaned = minimal_cleanup(cleaned, sample_rate)
    
    # Intelligent click removal (very conservative)
    cleaned = intelligent_click_removal(cleaned, sample_rate, sigma_threshold=5.0)
    
    return cleaned.astype(np.float32)

