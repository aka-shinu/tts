"""
Audio End Enhancement - Proven Methods

Uses librosa.effects.trim (industry standard) to remove trailing artifacts.
This is the same method used in production TTS systems.
"""

import numpy as np
import librosa
from ...config.quality_constants import AUDIO_SAMPLE_RATE


def enhance_audio_end(
    audio: np.ndarray,
    sample_rate: int = AUDIO_SAMPLE_RATE,
    remove_artifacts: bool = True,
    spectral_fade: bool = True,
    fade_ms: float = 60
) -> np.ndarray:
    """
    Audio end enhancement using librosa.effects.trim.
    
    This is the proven industry-standard method for removing trailing artifacts.
    Librosa uses RMS-based silence detection with configurable dB threshold.
    
    Args:
        audio: Audio array
        sample_rate: Sample rate
        remove_artifacts: Whether to trim artifacts using librosa
        spectral_fade: Unused, kept for API compatibility
        fade_ms: Fade-out duration in milliseconds
        
    Returns:
        Audio with smooth ending
    """
    if len(audio) < 100:
        return audio
    
    audio = audio.astype(np.float32).copy()
    original_len = len(audio)
    
    # Step 1: Use librosa.effects.trim to remove trailing silence/artifacts
    # top_db=30 means anything 30dB below peak is considered silence
    # This is the industry standard approach used in professional TTS
    if remove_artifacts:
        try:
            # Trim only the end (keep index[0] as 0 for start)
            _, index = librosa.effects.trim(
                audio, 
                top_db=30,  # Threshold: 30dB below peak = silence/artifact
                frame_length=2048,
                hop_length=512
            )
            
            # Only trim the end, not the start
            if index[1] < len(audio):
                trim_amount = len(audio) - index[1]
                if trim_amount > 0 and trim_amount < len(audio) // 2:  # Safety: don't trim more than half
                    audio = audio[:index[1]].copy()
                    print(f"[END_ENHANCER] librosa.trim removed {trim_amount} samples ({trim_amount/sample_rate*1000:.1f}ms)")
        except Exception as e:
            print(f"[END_ENHANCER] librosa.trim failed: {e}")
    
    # Step 2: Apply raised cosine fade-out
    fade_samples = int(fade_ms * sample_rate / 1000)
    fade_samples = min(fade_samples, len(audio) // 4)
    
    if fade_samples > 10:
        # Raised cosine (Hann) - mathematically optimal for smooth transitions
        t = np.linspace(0, np.pi, fade_samples)
        fade_curve = (1 + np.cos(t)) / 2  # 1 -> 0
        audio[-fade_samples:] *= fade_curve.astype(np.float32)
    
    # Step 3: Add small trailing silence
    trail_samples = int(10 * sample_rate / 1000)  # 10ms
    silence = np.zeros(trail_samples, dtype=np.float32)
    audio = np.concatenate([audio, silence])
    
    print(f"[END_ENHANCER] Applied: fade_out={fade_samples} samples, {original_len}->{len(audio)} samples")
    
    return audio
