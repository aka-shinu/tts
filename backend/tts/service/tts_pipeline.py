from typing import Optional, Dict, Any
import numpy as np
import torch
from .text.text_analyzer import detect_sentence_type, detect_emotional_cues, extract_linguistic_features
from .text.prosody_detector import analyze_prosody, detect_emphasis_points, identify_pause_locations
from .style.style_generator import generate_context_aware_style, apply_emotional_modulation
from .audio.audio_enhancer import enhance_naturalness
from .inference_handler import InferenceHandler


def synthesize_with_prosody(
    text: str,
    models_dict: Dict[str, Any],
    style_embedding: Optional[torch.Tensor] = None
) -> np.ndarray:
    text_analysis = {
        "sentence_type": detect_sentence_type(text),
        "emotional_cues": detect_emotional_cues(text),
        "linguistic_features": extract_linguistic_features(text)
    }
    
    prosody_data = analyze_prosody(text)
    prosody_data["emphasis_points"] = detect_emphasis_points(text)
    prosody_data["pause_locations"] = identify_pause_locations(text)
    
    if style_embedding is None:
        style_embedding = generate_context_aware_style(prosody_data, text_analysis)
    
    emotional_cues = prosody_data.get("emotional_cues", {})
    if emotional_cues:
        style_embedding = apply_emotional_modulation(style_embedding, emotional_cues)
    
    inference_handler = InferenceHandler(models_dict)
    
    audio = inference_handler.synthesize(text)
    
    if len(audio) > 0:
        audio = enhance_naturalness(audio, prosody_data)
    
    return audio.astype(np.float32)









