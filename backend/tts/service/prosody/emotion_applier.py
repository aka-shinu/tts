from typing import Dict
import torch
from ...config.prosody_constants import ENTHUSIASM_SCALE, EMPATHY_SCALE


def apply_emotion_to_style(
    style_embedding: torch.Tensor,
    emotion_data: Dict[str, float]
) -> torch.Tensor:
    """
    Apply professional emotional modulation to style embedding.
    Uses subtle scaling appropriate for business meetings.
    
    Args:
        style_embedding: Base style embedding tensor
        emotion_data: Dictionary with emotion scores (confidence, warmth, empathy, etc.)
        
    Returns:
        Emotionally modulated style embedding
    """
    if style_embedding is None:
        return style_embedding
    
    confidence = emotion_data.get("confidence", 0.0)
    warmth = emotion_data.get("warmth", 0.0)
    empathy = emotion_data.get("empathy", 0.0)
    emphasis = emotion_data.get("emphasis", 0.0)
    enthusiasm = emotion_data.get("enthusiasm", 0.0)
    concern = emotion_data.get("concern", 0.0)
    
    modulated = style_embedding.clone()
    
    total_emotion = confidence + warmth + empathy + emphasis + enthusiasm
    
    if total_emotion > 0.1:
        confidence_scale = 1.0 + confidence * 0.15
        warmth_scale = 1.0 + warmth * 0.12
        empathy_scale = 1.0 + empathy * 0.10
        emphasis_scale = 1.0 + emphasis * 0.08
        enthusiasm_scale = 1.0 + enthusiasm * 0.10
        
        combined_scale = (
            confidence_scale * 0.3 +
            warmth_scale * 0.25 +
            empathy_scale * 0.2 +
            emphasis_scale * 0.15 +
            enthusiasm_scale * 0.1
        )
        
        if concern > 0.2:
            concern_modulation = 1.0 - concern * 0.05
            combined_scale *= concern_modulation
        
        modulated = modulated * combined_scale
    
    return modulated


def modulate_style_with_prosody(
    style_embedding: torch.Tensor,
    prosody_modifiers: Dict[str, float]
) -> torch.Tensor:
    """
    Modulate style embedding with prosody information.
    
    Args:
        style_embedding: Base style embedding tensor
        prosody_modifiers: Dictionary with prosody modification factors
        
    Returns:
        Modulated style embedding
    """
    if style_embedding is None:
        return style_embedding
    
    style_scale = prosody_modifiers.get("style_scale", 1.0)
    
    if style_scale != 1.0:
        modulated = style_embedding * style_scale
        return modulated
    
    return style_embedding


def enhance_style_for_emotion(
    ref_s: torch.Tensor,
    s_pred: torch.Tensor,
    emotion_data: Dict[str, float],
    alpha: float,
    beta: float
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Enhance style blending with professional emotional modulation.
    Applies subtle, business-appropriate emotion scaling.
    
    Args:
        ref_s: Reference style tensor
        s_pred: Predicted style tensor
        emotion_data: Emotion scores (confidence, warmth, empathy, etc.)
        alpha: Reference style blending factor
        beta: Style embedding blending factor
        
    Returns:
        Tuple of (enhanced_ref, enhanced_s)
    """
    confidence = emotion_data.get("confidence", 0.0)
    warmth = emotion_data.get("warmth", 0.0)
    empathy = emotion_data.get("empathy", 0.0)
    emphasis = emotion_data.get("emphasis", 0.0)
    enthusiasm = emotion_data.get("enthusiasm", 0.0)
    concern = emotion_data.get("concern", 0.0)
    
    ref = s_pred[:, :128]
    s = s_pred[:, 128:]
    
    total_emotion = confidence + warmth + empathy + emphasis + enthusiasm
    
    if total_emotion > 0.1:
        emotion_scale = (
            1.0 +
            confidence * 0.12 +
            warmth * 0.10 +
            empathy * 0.08 +
            emphasis * 0.06 +
            enthusiasm * 0.08
        )
        
        if concern > 0.2:
            emotion_scale *= (1.0 - concern * 0.04)
        
        s = s * emotion_scale
        
        if total_emotion > 0.4:
            ref_scale = 1.0 + (total_emotion - 0.4) * 0.05
            ref = ref * ref_scale
    
    ref = alpha * ref + (1 - alpha) * ref_s[:, :128]
    s = beta * s + (1 - beta) * ref_s[:, 128:]
    
    return ref, s

