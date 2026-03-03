import numpy as np
from scipy import signal
from ...config.quality_constants import (
    AUDIO_SAMPLE_RATE,
    HIGH_PASS_CUTOFF_HZ,
    LOW_PASS_CUTOFF_HZ,
    ATTENUATION_FREQ_HZ,
    ATTENUATION_FACTOR,
    NOTCH_FREQUENCIES_HZ,
    NOTCH_Q_FACTOR,
    BUTTER_FILTER_ORDER,
    CLICK_DETECTION_THRESHOLD,
    SOFT_LIMITING_THRESHOLD,
    SOFT_LIMITING_COMPRESSION_RATIO,
    BUZZ_REMOVAL_WINDOW_SIZE,
)


def remove_buzz_and_glitches(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """Remove buzz sounds, glitches, and artifacts from audio."""
    if len(audio_array) == 0:
        return audio_array
    
    try:
        sos = signal.butter(BUTTER_FILTER_ORDER, HIGH_PASS_CUTOFF_HZ, btype='high', fs=sample_rate, output='sos')
        filtered = signal.sosfilt(sos, audio_array)
        filtered = filtered - np.mean(filtered)
        
        window_size = min(BUZZ_REMOVAL_WINDOW_SIZE, len(filtered) // 10)
        if window_size > 1:
            filtered = np.convolve(filtered, np.ones(window_size)/window_size, mode='same')
        
        return filtered.astype(np.float32)
    except Exception as e:
        print(f"Warning: Audio denoising failed: {e}")
        return audio_array


def remove_clicks_and_pops(audio_array: np.ndarray, threshold: float = CLICK_DETECTION_THRESHOLD) -> np.ndarray:
    """Remove clicks and pops by detecting and smoothing sudden amplitude changes."""
    if len(audio_array) < 10:
        return audio_array
    
    try:
        diff = np.abs(np.diff(audio_array))
        click_indices = np.where(diff > threshold)[0]
        
        if len(click_indices) > 0:
            cleaned = audio_array.copy()
            for idx in click_indices:
                if idx > 0 and idx < len(cleaned) - 1:
                    cleaned[idx] = (cleaned[idx-1] + cleaned[idx+1]) / 2.0
            
            return cleaned.astype(np.float32)
        
        return audio_array
    except Exception as e:
        print(f"Warning: Click removal failed: {e}")
        return audio_array


def remove_radio_noise(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """Remove radio-like noise artifacts using spectral subtraction and notch filtering."""
    if len(audio_array) < 100:
        return audio_array
    
    try:
        cleaned = audio_array.copy()
        
        rms = np.sqrt(np.mean(cleaned**2))
        if rms < 0.001:
            return cleaned
        
        for freq in NOTCH_FREQUENCIES_HZ:
            if freq < sample_rate / 2:
                w0 = freq / (sample_rate / 2)
                if 0 < w0 < 1:
                    b, a = signal.iirnotch(w0, NOTCH_Q_FACTOR)
                    cleaned = signal.filtfilt(b, a, cleaned)
        
        nyquist = sample_rate / 2
        if LOW_PASS_CUTOFF_HZ < nyquist:
            sos = signal.butter(BUTTER_FILTER_ORDER, LOW_PASS_CUTOFF_HZ, btype='low', fs=sample_rate, output='sos')
            cleaned = signal.sosfilt(sos, cleaned)
        
        if sample_rate >= 16000:
            try:
                from scipy.fft import fft, ifft
                fft_audio = fft(cleaned)
                freqs = np.fft.fftfreq(len(cleaned), 1/sample_rate)
                
                mask = np.abs(freqs) > ATTENUATION_FREQ_HZ
                fft_audio[mask] *= ATTENUATION_FACTOR
                
                mask_very_high = np.abs(freqs) > 10000
                fft_audio[mask_very_high] *= 0.3
                
                cleaned = np.real(ifft(fft_audio))
            except Exception:
                pass
        
        cleaned = cleaned - np.mean(cleaned)
        
        return cleaned.astype(np.float32)
    except Exception as e:
        print(f"Warning: Radio noise removal failed: {e}")
        return audio_array


def apply_soft_limiting(audio_array: np.ndarray, threshold: float = SOFT_LIMITING_THRESHOLD) -> np.ndarray:
    """Apply soft limiting to prevent harsh clipping and distortion."""
    if len(audio_array) == 0:
        return audio_array
    
    try:
        abs_audio = np.abs(audio_array)
        mask = abs_audio > threshold
        
        if np.any(mask):
            ratio = SOFT_LIMITING_COMPRESSION_RATIO
            compressed = audio_array.copy()
            compressed[mask] = np.sign(compressed[mask]) * (
                threshold + (abs_audio[mask] - threshold) * ratio
            )
            return compressed.astype(np.float32)
        
        return audio_array
    except Exception as e:
        print(f"Warning: Soft limiting failed: {e}")
        return audio_array

