from typing import Dict
from ...config.energy_constants import (
    ENERGY_SPEED_MIN,
    ENERGY_SPEED_MAX,
)


def calculate_speed_factor(energy: float) -> float:
    speed_ratio = ENERGY_SPEED_MAX - energy * (ENERGY_SPEED_MAX - ENERGY_SPEED_MIN)
    return max(ENERGY_SPEED_MIN, min(ENERGY_SPEED_MAX, speed_ratio))


def calculate_intensity_factor(emotion_data: Dict) -> float:
    enthusiasm = emotion_data.get("enthusiasm", 0.0)
    emphasis = emotion_data.get("emphasis", 0.0)
    confidence = emotion_data.get("confidence", 0.0)
    
    intensity = (enthusiasm * 0.4) + (emphasis * 0.35) + (confidence * 0.25)
    return max(0.0, min(1.0, intensity))









