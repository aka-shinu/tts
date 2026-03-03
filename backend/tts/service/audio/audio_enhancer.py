from typing import Dict, List
import numpy as np
from ...config.audio_constants import AUDIO_SAMPLE_RATE
from .prosody_processor import apply_pitch_variation, adjust_rhythm, add_stress_patterns


def add_breath_pauses(audio: np.ndarray, pause_locations: List[int]) -> np.ndarray:
    if not pause_locations:
        return audio
    
    sample_rate = AUDIO_SAMPLE_RATE
    pause_duration_samples = int(0.15 * sample_rate)
    
    enhanced_audio = []
    current_pos = 0
    
    for pause_pos in pause_locations:
        if pause_pos < len(audio):
            segment = audio[current_pos:pause_pos]
            enhanced_audio.append(segment)
            
            pause = np.zeros(pause_duration_samples, dtype=np.float32)
            enhanced_audio.append(pause)
            
            current_pos = pause_pos
    
    if current_pos < len(audio):
        enhanced_audio.append(audio[current_pos:])
    
    if enhanced_audio:
        return np.concatenate(enhanced_audio)
    return audio


def smooth_transitions(audio: np.ndarray) -> np.ndarray:
    if len(audio) < 100:
        return audio
    
    window_size = 50
    smoothed = audio.copy()
    
    for i in range(window_size, len(audio) - window_size):
        window = audio[i - window_size:i + window_size]
        smoothed[i] = np.mean(window)
    
    return smoothed.astype(np.float32)


def enhance_naturalness(audio: np.ndarray, prosody_data: Dict) -> np.ndarray:
    enhanced = audio.copy()
    
    enhanced = apply_pitch_variation(enhanced, prosody_data)
    
    rhythm_factor = prosody_data.get("rhythm_factor", 1.0)
    enhanced = adjust_rhythm(enhanced, rhythm_factor)
    
    emphasis_points = prosody_data.get("emphasis_points", [])
    enhanced = add_stress_patterns(enhanced, emphasis_points)
    
    enhanced = smooth_transitions(enhanced)
    
    return enhanced.astype(np.float32)

