from typing import Dict
from .f0_variance_estimator import estimate_f0_variance
from .speed_factor_calculator import calculate_intensity_factor
from ..prosody.prosody_analyzer import analyze_text_prosody, extract_emotion_from_text
from ...config.energy_constants import (
    ENERGY_F0_VARIANCE_WEIGHT,
    ENERGY_SPEED_WEIGHT,
    ENERGY_INTENSITY_WEIGHT,
)


def calculate_energy(text: str) -> float:
    prosody_data = analyze_text_prosody(text)
    emotion_data = extract_emotion_from_text(text)
    
    f0_variance = estimate_f0_variance(prosody_data, emotion_data)
    intensity_factor = calculate_intensity_factor(emotion_data)
    
    speed_factor = 1.0 - f0_variance * 0.5
    
    energy = (
        f0_variance * ENERGY_F0_VARIANCE_WEIGHT +
        speed_factor * ENERGY_SPEED_WEIGHT +
        intensity_factor * ENERGY_INTENSITY_WEIGHT
    )
    
    return max(0.0, min(1.0, energy))


def calculate_energy_parameters(text: str) -> Dict[str, float]:
    energy = calculate_energy(text)
    
    from .speed_factor_calculator import calculate_speed_factor
    from ...config.energy_constants import (
        ENERGY_BETA_MIN,
        ENERGY_BETA_MAX,
        ENERGY_EMBEDDING_MIN,
        ENERGY_EMBEDDING_MAX,
    )
    
    beta = ENERGY_BETA_MIN + energy * (ENERGY_BETA_MAX - ENERGY_BETA_MIN)
    speed_ratio = calculate_speed_factor(energy)
    embedding_scale = ENERGY_EMBEDDING_MIN + energy * (ENERGY_EMBEDDING_MAX - ENERGY_EMBEDDING_MIN)
    
    return {
        "energy": energy,
        "beta": beta,
        "speed_ratio": speed_ratio,
        "embedding_scale": embedding_scale,
    }









