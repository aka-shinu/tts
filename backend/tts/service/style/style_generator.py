from typing import Dict, Any, Optional
import torch
import numpy as np
from ...config.style_constants import STYLE_STRENGTH_DEFAULT
from ...config.prosody_constants import MIN_PITCH_VARIATION, MAX_PITCH_VARIATION, ENTHUSIASM_SCALE, EMPATHY_SCALE


def generate_context_aware_style(prosody_data: Dict[str, Any], text_analysis: Dict[str, Any]) -> torch.Tensor:
    base_style = torch.randn(1, 1, 256)
    
    pitch_variation = prosody_data.get("pitch_variation", 1.0)
    rhythm_factor = prosody_data.get("rhythm_factor", 1.0)
    
    style_modifier = torch.ones_like(base_style)
    style_modifier *= pitch_variation
    
    emotional_cues = prosody_data.get("emotional_cues", {})
    enthusiasm = emotional_cues.get("enthusiasm", 0.0)
    empathy = emotional_cues.get("empathy", 0.0)
    
    if enthusiasm > 0.3:
        style_modifier *= (1.0 + enthusiasm * 0.1)
    
    if empathy > 0.3:
        style_modifier *= (1.0 + empathy * 0.05)
    
    context_style = base_style * style_modifier
    
    return context_style


def apply_emotional_modulation(base_style: torch.Tensor, emotion: Dict[str, float]) -> torch.Tensor:
    modulated_style = base_style.clone()
    
    enthusiasm = emotion.get("enthusiasm", 0.0)
    empathy = emotion.get("empathy", 0.0)
    
    if enthusiasm > 0.5:
        scale = 1.0 + (enthusiasm - 0.5) * 0.2
        modulated_style *= scale
    
    if empathy > 0.5:
        scale = 1.0 + (empathy - 0.5) * 0.1
        modulated_style *= scale
    
    return modulated_style

