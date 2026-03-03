from typing import Dict
from ...config.energy_constants import (
    F0_VARIANCE_BASE,
    F0_VARIANCE_QUESTION_BOOST,
    F0_VARIANCE_EXCLAMATION_BOOST,
    F0_VARIANCE_ENTHUSIASM_WEIGHT,
    F0_VARIANCE_EMPHASIS_WEIGHT,
    F0_VARIANCE_PUNCTUATION_WEIGHT,
)


def estimate_f0_variance(prosody_data: Dict, emotion_data: Dict) -> float:
    variance = F0_VARIANCE_BASE
    
    sentence_type = prosody_data.get("sentence_type", "statement")
    if sentence_type == "question":
        variance += F0_VARIANCE_QUESTION_BOOST
    elif sentence_type == "exclamation":
        variance += F0_VARIANCE_EXCLAMATION_BOOST
    
    enthusiasm = emotion_data.get("enthusiasm", 0.0)
    emphasis = emotion_data.get("emphasis", 0.0)
    variance += enthusiasm * F0_VARIANCE_ENTHUSIASM_WEIGHT
    variance += emphasis * F0_VARIANCE_EMPHASIS_WEIGHT
    
    linguistic_features = prosody_data.get("linguistic_features", {})
    exclamation_count = linguistic_features.get("has_exclamation", False)
    question_count = linguistic_features.get("has_question", False)
    punctuation_density = (exclamation_count + question_count) * F0_VARIANCE_PUNCTUATION_WEIGHT
    variance += punctuation_density
    
    return max(0.0, min(1.0, variance))









