"""
Audio Start Enhancement - Simple & Effective

Uses only proven techniques:
1. Small lead-in silence (prevents playback clicks)
2. Raised cosine fade-in (mathematically optimal)
"""

import numpy as np
from ...config.quality_constants import AUDIO_SAMPLE_RATE


def enhance_audio_start(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    add_silence: bool = True,
    fade_ms: float = 15
) -> np.ndarray:
    """
    Simple audio start enhancement.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        add_silence: Whether to add small lead-in silence
        fade_ms: Fade-in duration in milliseconds
        
    Returns:
        Audio with smooth start
    """
    if len(audio) < 100:
        return audio
    
    audio = audio.astype(np.float32).copy()
    original_len = len(audio)
    
    # Step 1: Apply raised cosine fade-in
    fade_samples = int(fade_ms * sample_rate / 1000)
    fade_samples = min(fade_samples, len(audio) // 4)
    
    if fade_samples > 10:
        # Raised cosine (Hann) - mathematically optimal for smooth transitions
        t = np.linspace(0, np.pi, fade_samples)
        fade_curve = (1 - np.cos(t)) / 2  # 0 -> 1
        audio[:fade_samples] *= fade_curve.astype(np.float32)
    
    # Step 2: Add small lead-in silence
    if add_silence:
        lead_samples = int(10 * sample_rate / 1000)  # 10ms
        silence = np.zeros(lead_samples, dtype=np.float32)
        audio = np.concatenate([silence, audio])
    
    print(f"[START_ENHANCER] Applied: fade_in={fade_samples} samples, lead_silence={10 if add_silence else 0}ms, {original_len}->{len(audio)} samples")
    
    return audio
