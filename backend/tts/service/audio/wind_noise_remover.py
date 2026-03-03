from typing import Optional
import numpy as np
from ...config.quality_constants import (
    HIGH_PASS_CUTOFF_HZ,
    BUTTER_FILTER_ORDER,
    AUDIO_SAMPLE_RATE,
    END_CLEAN_DURATION_MS,
    END_FADE_DURATION_MS,
    DC_OFFSET_WINDOW_MS,
)


def remove_wind_noise(audio_region: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Removes wind noise and low-frequency rumble using high-pass filtering.
    Note: This removes LOW frequencies (keeps high frequencies), so it does NOT
    remove high-frequency artifacts like "hzz" sounds. For those, use low-pass filtering.
    """
    if len(audio_region) < 10:
        return audio_region
    
    try:
        from scipy import signal
        
        sos = signal.butter(
            BUTTER_FILTER_ORDER,
            HIGH_PASS_CUTOFF_HZ,
            btype='high',
            fs=sample_rate,
            output='sos'
        )
        filtered = signal.sosfilt(sos, audio_region)
        return filtered.astype(np.float32)
    except Exception as e:
        print(f"Warning: Wind noise removal failed: {e}")
        return audio_region


def remove_dc_offset_median(audio_region: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    if len(audio_region) < 10:
        return audio_region
    
    window_samples = int(DC_OFFSET_WINDOW_MS * sample_rate / 1000)
    window_samples = min(window_samples, len(audio_region))
    
    if window_samples < 10:
        dc_offset = np.median(audio_region)
    else:
        dc_offset = np.median(audio_region[-window_samples:])
    
    return (audio_region - dc_offset).astype(np.float32)


def apply_end_fade(audio_region: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    if len(audio_region) < 10:
        return audio_region
    
    fade_samples = int(END_FADE_DURATION_MS * sample_rate / 1000)
    fade_samples = min(fade_samples, len(audio_region))
    
    if fade_samples > 0:
        t = np.linspace(0, 1, fade_samples)
        fade_out = np.exp(-2 * t)
        audio_region[-fade_samples:] *= fade_out
    
    return audio_region.astype(np.float32)




