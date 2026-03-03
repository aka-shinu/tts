from typing import Dict, List
import numpy as np
from ...config.prosody_constants import MIN_PITCH_VARIATION, MAX_PITCH_VARIATION


def apply_pitch_variation(audio: np.ndarray, prosody_data: Dict) -> np.ndarray:
    pitch_variation = prosody_data.get("pitch_variation", 1.0)
    
    if pitch_variation == 1.0:
        return audio
    
    pitch_variation = np.clip(pitch_variation, MIN_PITCH_VARIATION, MAX_PITCH_VARIATION)
    
    from scipy import signal
    
    new_length = int(len(audio) / pitch_variation)
    pitch_shifted = signal.resample(audio, new_length)
    
    return pitch_shifted.astype(np.float32)


def adjust_rhythm(audio: np.ndarray, rhythm_factor: float) -> np.ndarray:
    if rhythm_factor == 1.0:
        return audio
    
    from scipy import signal
    
    new_length = int(len(audio) * rhythm_factor)
    rhythm_adjusted = signal.resample(audio, new_length)
    
    return rhythm_adjusted.astype(np.float32)


def add_stress_patterns(audio: np.ndarray, emphasis_points: List[int]) -> np.ndarray:
    if not emphasis_points:
        return audio
    
    emphasized_audio = audio.copy()
    
    sample_rate = 24000
    word_duration_samples = len(audio) // max(len(emphasis_points) + 1, 1)
    
    for point in emphasis_points:
        start_idx = point * word_duration_samples
        end_idx = min(start_idx + word_duration_samples, len(emphasized_audio))
        
        if start_idx < len(emphasized_audio):
            emphasis_factor = 1.15
            emphasized_audio[start_idx:end_idx] *= emphasis_factor
    
    emphasized_audio = np.clip(emphasized_audio, -1.0, 1.0)
    
    return emphasized_audio.astype(np.float32)

