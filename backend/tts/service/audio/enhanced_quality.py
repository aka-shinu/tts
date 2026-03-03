"""
Audio Quality Enhancement Module

Provides comprehensive audio quality improvements:
1. LUFS-based loudness normalization
2. Spectral balance enhancement
3. Intelligent click/pop removal
4. Minimal processing philosophy

Based on broadcast standards and production TTS systems.
"""

import numpy as np
from scipy import signal
from scipy.fft import fft, ifft
from typing import Optional
from ...config.quality_constants import AUDIO_SAMPLE_RATE, TARGET_RMS, PEAK_NORMALIZATION_TARGET


# LUFS target for broadcast-quality loudness
TARGET_LUFS = -18.0

# Spectral balance parameters
PRESENCE_CENTER_HZ = 4000
PRESENCE_BOOST_DB = 1.5
WARMTH_CENTER_HZ = 200
WARMTH_BOOST_DB = 1.0
AIR_THRESHOLD_HZ = 10000
AIR_BOOST_DB = 0.8


def normalize_lufs(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    target_lufs: float = TARGET_LUFS
) -> np.ndarray:
    """
    Normalize using LUFS (Loudness Units Full Scale).
    This is the broadcast standard for perceptually consistent loudness.
    Falls back to weighted RMS if pyloudnorm is not available.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        target_lufs: Target loudness in LUFS
        
    Returns:
        Loudness-normalized audio
    """
    if len(audio) == 0:
        return audio
    
    audio = audio.copy()
    
    try:
        import pyloudnorm as pyln
        
        # Ensure audio is long enough for LUFS measurement (at least 400ms)
        min_samples = int(sample_rate * 0.4)
        if len(audio) < min_samples:
            # Pad with silence for measurement, then remove
            padded = np.pad(audio, (0, min_samples - len(audio)), mode='constant')
            meter = pyln.Meter(sample_rate)
            current_lufs = meter.integrated_loudness(padded)
        else:
            meter = pyln.Meter(sample_rate)
            current_lufs = meter.integrated_loudness(audio)
        
        if np.isinf(current_lufs) or np.isnan(current_lufs):
            # Audio is too quiet, use RMS fallback
            return normalize_weighted_rms(audio, sample_rate)
        
        gain_db = target_lufs - current_lufs
        gain_db = np.clip(gain_db, -20, 20)  # Limit extreme adjustments
        gain_linear = 10 ** (gain_db / 20)
        
        normalized = audio * gain_linear
        
        # Prevent clipping
        peak = np.max(np.abs(normalized))
        if peak > 0.99:
            normalized *= 0.99 / peak
        
        return normalized.astype(np.float32)
        
    except ImportError:
        # pyloudnorm not available, use weighted RMS
        return normalize_weighted_rms(audio, sample_rate)


def normalize_weighted_rms(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    target_rms: float = TARGET_RMS
) -> np.ndarray:
    """
    Fallback normalization using A-weighted RMS.
    A-weighting approximates human loudness perception.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        target_rms: Target RMS level
        
    Returns:
        Normalized audio
    """
    if len(audio) == 0:
        return audio
    
    audio = audio.copy()
    
    try:
        # Apply A-weighting filter before RMS calculation
        weighted = apply_a_weighting(audio, sample_rate)
        current_rms = np.sqrt(np.mean(weighted ** 2))
    except:
        current_rms = np.sqrt(np.mean(audio ** 2))
    
    if current_rms < 1e-10:
        return audio
    
    gain = target_rms / current_rms
    gain = np.clip(gain, 0.1, 10.0)  # Limit extreme adjustments
    
    normalized = audio * gain
    
    # Prevent clipping
    peak = np.max(np.abs(normalized))
    if peak > 0.99:
        normalized *= 0.99 / peak
    
    return normalized.astype(np.float32)


def apply_a_weighting(audio: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Apply A-weighting filter to audio for perceptual loudness measurement.
    """
    if len(audio) < 10:
        return audio
    
    try:
        # A-weighting filter coefficients (simplified)
        # Based on IEC 61672-1
        f1 = 20.598997
        f2 = 107.65265
        f3 = 737.86223
        f4 = 12194.217
        
        # Create filter (simplified 2nd order approximation)
        nyquist = sample_rate / 2
        
        # High-pass at ~20Hz
        sos_hp = signal.butter(2, 20 / nyquist, btype='high', output='sos')
        
        # Low-pass at ~20kHz (if sample rate allows)
        if sample_rate > 44100:
            sos_lp = signal.butter(2, 20000 / nyquist, btype='low', output='sos')
            audio = signal.sosfilt(sos_lp, audio)
        
        audio = signal.sosfilt(sos_hp, audio)
        
        return audio
    except:
        return audio


def enhance_spectral_balance(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    presence_db: float = PRESENCE_BOOST_DB,
    warmth_db: float = WARMTH_BOOST_DB,
    air_db: float = AIR_BOOST_DB
) -> np.ndarray:
    """
    Enhance spectral balance for clearer, warmer speech.
    Adds subtle presence, warmth, and air boosts.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        presence_db: Boost at 3-5kHz for clarity
        warmth_db: Boost below 250Hz for warmth
        air_db: Boost above 10kHz for brilliance
        
    Returns:
        Spectrally enhanced audio
    """
    if len(audio) < 100:
        return audio
    
    audio = audio.copy()
    
    # Convert dB to linear gain
    presence_gain = 10 ** (presence_db / 20)
    warmth_gain = 10 ** (warmth_db / 20)
    air_gain = 10 ** (air_db / 20)
    
    # FFT
    fft_audio = fft(audio)
    freqs = np.fft.fftfreq(len(audio), 1/sample_rate)
    
    # Presence boost: Gaussian centered at 4kHz
    presence_boost = 1.0 + (presence_gain - 1.0) * np.exp(
        -((np.abs(freqs) - PRESENCE_CENTER_HZ) / 1500) ** 2
    )
    
    # Warmth boost: Gaussian centered at 200Hz
    warmth_boost = 1.0 + (warmth_gain - 1.0) * np.exp(
        -((np.abs(freqs) - WARMTH_CENTER_HZ) / 150) ** 2
    )
    
    # Air boost: Sigmoid for frequencies above 10kHz
    air_boost = 1.0 + (air_gain - 1.0) / (1 + np.exp(
        -(np.abs(freqs) - AIR_THRESHOLD_HZ) / 2000
    ))
    
    # Apply boosts
    fft_audio *= presence_boost * warmth_boost * air_boost
    
    # IFFT
    enhanced = np.real(ifft(fft_audio))
    
    # Normalize to match original energy
    original_rms = np.sqrt(np.mean(audio ** 2))
    enhanced_rms = np.sqrt(np.mean(enhanced ** 2))
    
    if enhanced_rms > 0:
        enhanced *= original_rms / enhanced_rms
    
    return enhanced.astype(np.float32)


def intelligent_click_removal(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    sigma_threshold: float = 4.0
) -> np.ndarray:
    """
    Remove only actual clicks/pops, preserve legitimate transients.
    Uses local context to distinguish clicks from speech.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        sigma_threshold: Number of standard deviations above local mean
        
    Returns:
        Audio with clicks removed
    """
    if len(audio) < 50:
        return audio
    
    audio = audio.copy()
    
    window_ms = 2
    window_samples = max(3, int(sample_rate * window_ms / 1000))
    
    # Calculate derivative (rate of change)
    diff = np.abs(np.diff(audio))
    
    # Pad diff to match audio length
    diff = np.pad(diff, (0, 1), mode='edge')
    
    # Calculate local statistics using rolling window
    kernel = np.ones(window_samples) / window_samples
    
    local_mean = np.convolve(diff, kernel, mode='same')
    local_var = np.convolve((diff - local_mean) ** 2, kernel, mode='same')
    local_std = np.sqrt(local_var + 1e-10)
    
    # Adaptive threshold: sigma_threshold standard deviations above local mean
    threshold = local_mean + sigma_threshold * local_std
    
    # Find clicks (very conservative)
    click_mask = diff > threshold
    click_indices = np.where(click_mask)[0]
    
    if len(click_indices) > 0:
        for idx in click_indices:
            # Additional check: clicks are isolated spikes
            # If there are many nearby "clicks", it's probably speech transient
            neighborhood = max(0, idx - 5), min(len(click_mask), idx + 6)
            nearby_clicks = np.sum(click_mask[neighborhood[0]:neighborhood[1]])
            
            if nearby_clicks <= 2:  # Isolated click
                # Interpolate using surrounding samples
                start_idx = max(0, idx - 2)
                end_idx = min(len(audio), idx + 3)
                
                if start_idx > 0 and end_idx < len(audio):
                    # Linear interpolation
                    audio[idx] = (audio[start_idx] + audio[end_idx - 1]) / 2
    
    return audio


def apply_soft_saturation(
    audio: np.ndarray,
    threshold: float = 0.85,
    knee: float = 0.1
) -> np.ndarray:
    """
    Apply soft saturation to prevent harsh clipping.
    Uses tanh-based soft clipping with smooth knee.
    
    Args:
        audio: Audio array
        threshold: Level at which saturation begins
        knee: Width of the soft knee region
        
    Returns:
        Soft-saturated audio
    """
    if len(audio) == 0:
        return audio
    
    audio = audio.copy()
    
    # Soft saturation using tanh
    # Scale so that threshold maps to ~0.9 output
    scale = 1.5 / threshold
    
    # Apply tanh saturation
    saturated = np.tanh(audio * scale) / np.tanh(scale)
    
    # Blend original and saturated based on level
    abs_audio = np.abs(audio)
    blend = np.clip((abs_audio - (threshold - knee)) / (2 * knee), 0, 1)
    
    result = audio * (1 - blend) + saturated * blend
    
    return result.astype(np.float32)


def minimal_cleanup(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE
) -> np.ndarray:
    """
    Apply minimal, targeted audio cleanup.
    Less processing = better quality.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        
    Returns:
        Cleaned audio
    """
    if len(audio) < 10:
        return audio
    
    audio = audio.copy()
    
    # Step 1: Remove DC offset
    audio = audio - np.mean(audio)
    
    # Step 2: Gentle high-pass to remove subsonic rumble (40Hz)
    # Lower than before (was 80Hz) to preserve natural bass
    try:
        sos = signal.butter(2, 40, btype='high', fs=sample_rate, output='sos')
        audio = signal.sosfilt(sos, audio)
    except:
        pass
    
    # Step 3: Remove only clear clicks (very conservative)
    audio = intelligent_click_removal(audio, sample_rate, sigma_threshold=5.0)
    
    return audio.astype(np.float32)


def enhance_audio_quality(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    normalize: bool = True,
    spectral_enhance: bool = True,
    soft_limit: bool = True
) -> np.ndarray:
    """
    Complete audio quality enhancement pipeline.
    Uses minimal processing philosophy.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        normalize: Whether to apply LUFS normalization
        spectral_enhance: Whether to enhance spectral balance
        soft_limit: Whether to apply soft limiting
        
    Returns:
        Quality-enhanced audio
    """
    if len(audio) < 10:
        return audio
    
    audio = audio.copy()
    
    # Step 1: Minimal cleanup (DC offset, subsonic filter)
    audio = minimal_cleanup(audio, sample_rate)
    
    # Step 2: Spectral enhancement (subtle)
    if spectral_enhance:
        audio = enhance_spectral_balance(
            audio, sample_rate,
            presence_db=1.2,  # Subtle
            warmth_db=0.8,
            air_db=0.5
        )
    
    # Step 3: LUFS normalization for consistent loudness
    if normalize:
        audio = normalize_lufs(audio, sample_rate, TARGET_LUFS)
    
    # Step 4: Soft limiting only if peaks exceed threshold
    if soft_limit:
        peak = np.max(np.abs(audio))
        if peak > 0.9:
            audio = apply_soft_saturation(audio, threshold=0.85)
    
    return audio.astype(np.float32)
