import numpy as np
from scipy import signal
from typing import List
from ...config.chunking_constants import (
    BOUNDARY_WINDOW_MS,
    BOUNDARY_SMOOTHING_WINDOW_SIZE,
    BOUNDARY_CROSSFADE_LENGTH_RATIO,
    MIN_BOUNDARY_REGION_SAMPLES,
)
from ...config.quality_constants import (
    AUDIO_SAMPLE_RATE,
    BOUNDARY_LOW_PASS_CUTOFF_HZ,
    BOUNDARY_BUTTER_FILTER_ORDER,
)


def clean_boundary_regions(audio: np.ndarray, boundary_positions: List[int]) -> np.ndarray:
    """
    Apply aggressive cleaning to boundary regions to remove radio artifacts.
    
    Args:
        audio: Concatenated audio array
        boundary_positions: List of sample positions where chunk boundaries occur
        
    Returns:
        Audio with cleaned boundary regions
    """
    if not boundary_positions:
        return audio
    
    cleaned = audio.copy()
    boundary_window = int(BOUNDARY_WINDOW_MS * AUDIO_SAMPLE_RATE / 1000)
    
    for boundary_pos in boundary_positions:
        start = max(0, boundary_pos - boundary_window)
        end = min(len(cleaned), boundary_pos + boundary_window)
        
        if end - start > MIN_BOUNDARY_REGION_SAMPLES:
            boundary_region = cleaned[start:end].copy()
            
            sos = signal.butter(
                BOUNDARY_BUTTER_FILTER_ORDER,
                BOUNDARY_LOW_PASS_CUTOFF_HZ,
                btype='low',
                fs=AUDIO_SAMPLE_RATE,
                output='sos'
            )
            boundary_region = signal.sosfilt(sos, boundary_region)
            
            window_size = BOUNDARY_SMOOTHING_WINDOW_SIZE
            smoothed = np.convolve(
                boundary_region,
                np.ones(window_size)/window_size,
                mode='same'
            )
            
            try:
                from scipy.fft import fft, ifft
                fft_audio = fft(smoothed)
                freqs = np.fft.fftfreq(len(smoothed), 1/AUDIO_SAMPLE_RATE)
                
                mask_high = np.abs(freqs) > 8000
                fft_audio[mask_high] *= 0.3
                
                mask_very_high = np.abs(freqs) > 10000
                fft_audio[mask_very_high] *= 0.1
                
                smoothed = np.real(ifft(fft_audio))
            except Exception:
                pass
            
            fade_length = int(min(
                boundary_window * BOUNDARY_CROSSFADE_LENGTH_RATIO,
                len(boundary_region) * BOUNDARY_CROSSFADE_LENGTH_RATIO
            ))
            
            if fade_length > 0:
                t_in = np.linspace(0, np.pi, fade_length)
                fade_in = (1 - np.cos(t_in)) / 2
                t_out = np.linspace(0, np.pi, fade_length)
                fade_out = (1 + np.cos(t_out)) / 2
                
                if start > 0:
                    blend_start = min(fade_length, len(boundary_region))
                    smoothed[:blend_start] = (
                        smoothed[:blend_start] * fade_in[:blend_start] +
                        boundary_region[:blend_start] * (1 - fade_in[:blend_start])
                    )
                
                if end < len(cleaned):
                    blend_end = min(fade_length, len(boundary_region))
                    smoothed[-blend_end:] = (
                        smoothed[-blend_end:] * fade_out[:blend_end] +
                        boundary_region[-blend_end:] * (1 - fade_out[:blend_end])
                    )
            
            cleaned[start:end] = smoothed
    
    return cleaned

