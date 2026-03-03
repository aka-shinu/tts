import numpy as np
from scipy import signal
from typing import Optional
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
    SMOOTHING_WINDOW_SIZE,
    BUZZ_REMOVAL_WINDOW_SIZE,
    TRANSITION_SMOOTHING_WINDOW_MS,
)


def remove_buzz_and_glitches(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Remove buzz sounds, glitches, and artifacts from audio.
    Uses high-pass filtering and smoothing to clean the audio.
    """
    if len(audio_array) == 0:
        return audio_array
    
    try:
        sos = signal.butter(BUTTER_FILTER_ORDER, HIGH_PASS_CUTOFF_HZ, btype='high', fs=sample_rate, output='sos')
        filtered = signal.sosfilt(sos, audio_array)
        
        # Remove DC offset
        filtered = filtered - np.mean(filtered)
        
        window_size = min(BUZZ_REMOVAL_WINDOW_SIZE, len(filtered) // 10)
        if window_size > 1:
            filtered = np.convolve(filtered, np.ones(window_size)/window_size, mode='same')
        
        return filtered.astype(np.float32)
    except Exception as e:
        print(f"Warning: Audio denoising failed: {e}")
        return audio_array


def remove_clicks_and_pops(audio_array: np.ndarray, threshold: float = CLICK_DETECTION_THRESHOLD) -> np.ndarray:
    """
    Remove clicks and pops by detecting and smoothing sudden amplitude changes.
    """
    if len(audio_array) < 10:
        return audio_array
    
    try:
        # Detect sudden changes (potential clicks)
        diff = np.abs(np.diff(audio_array))
        click_indices = np.where(diff > threshold)[0]
        
        if len(click_indices) > 0:
            # Smooth out clicks by interpolating
            cleaned = audio_array.copy()
            for idx in click_indices:
                if idx > 0 and idx < len(cleaned) - 1:
                    # Replace with average of neighbors
                    cleaned[idx] = (cleaned[idx-1] + cleaned[idx+1]) / 2.0
            
            return cleaned.astype(np.float32)
        
        return audio_array
    except Exception as e:
        print(f"Warning: Click removal failed: {e}")
        return audio_array


def apply_soft_limiting(audio_array: np.ndarray, threshold: float = SOFT_LIMITING_THRESHOLD) -> np.ndarray:
    """
    Apply soft limiting to prevent harsh clipping and distortion.
    """
    if len(audio_array) == 0:
        return audio_array
    
    try:
        # Soft limiter: compress values above threshold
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


def remove_radio_noise(audio_array: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Remove radio-like noise artifacts (high-frequency hiss, static, interference).
    Uses spectral subtraction and notch filtering to target common radio noise frequencies.
    """
    if len(audio_array) < 100:
        return audio_array
    
    try:
        cleaned = audio_array.copy()
        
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
                
                cleaned = np.real(ifft(fft_audio))
            except Exception:
                pass
        
        # 4. Remove DC offset and normalize
        cleaned = cleaned - np.mean(cleaned)
        
        return cleaned.astype(np.float32)
    except Exception as e:
        print(f"Warning: Radio noise removal failed: {e}")
        return audio_array


def smooth_transitions(audio_array: np.ndarray, window_ms: int = TRANSITION_SMOOTHING_WINDOW_MS, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Smooth transitions between audio segments to prevent glitches.
    """
    if len(audio_array) < 100:
        return audio_array
    
    try:
        window_samples = int(window_ms * sample_rate / 1000)
        if window_samples < 2:
            return audio_array
        
        # Apply gentle smoothing at segment boundaries
        smoothed = audio_array.copy()
        
        # Smooth beginning
        fade_in_samples = min(window_samples, len(smoothed) // 10)
        if fade_in_samples > 1:
            fade_in = np.linspace(0, 1, fade_in_samples)
            smoothed[:fade_in_samples] *= fade_in
        
        # Smooth end
        fade_out_samples = min(window_samples, len(smoothed) // 10)
        if fade_out_samples > 1:
            fade_out = np.linspace(1, 0, fade_out_samples)
            smoothed[-fade_out_samples:] *= fade_out
        
        return smoothed.astype(np.float32)
    except Exception as e:
        print(f"Warning: Transition smoothing failed: {e}")
        return audio_array

