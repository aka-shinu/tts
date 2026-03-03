from typing import Dict, List
from ..text.prosody_detector import analyze_prosody, detect_emphasis_points, identify_pause_locations
from ..text.text_analyzer import detect_emotional_cues


def analyze_text_prosody(text: str) -> Dict:
    """
    Analyze text to extract prosody and emotional information.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Dictionary containing prosody data (pitch, rhythm, emotion, emphasis, pauses)
    """
    prosody_data = analyze_prosody(text)
    prosody_data["emphasis_points"] = detect_emphasis_points(text)
    prosody_data["pause_locations"] = identify_pause_locations(text)
    
    return prosody_data


def extract_emotion_from_text(text: str) -> Dict[str, float]:
    """
    Extract emotional cues from text.
    
    Args:
        text: Input text
        
    Returns:
        Dictionary with emotion scores (enthusiasm, empathy, etc.)
    """
    return detect_emotional_cues(text)


def get_prosody_modifiers(prosody_data: Dict) -> Dict[str, float]:
    """
    Extract prosody modification factors from prosody data.
    
    Args:
        prosody_data: Prosody analysis results
        
    Returns:
        Dictionary with modification factors for style embedding
    """
    emotional_cues = prosody_data.get("emotional_cues", {})
    enthusiasm = emotional_cues.get("enthusiasm", 0.0)
    empathy = emotional_cues.get("empathy", 0.0)
    pitch_variation = prosody_data.get("pitch_variation", 1.0)
    rhythm_factor = prosody_data.get("rhythm_factor", 1.0)
    
    return {
        "enthusiasm": enthusiasm,
        "empathy": empathy,
        "pitch_variation": pitch_variation,
        "rhythm_factor": rhythm_factor,
        "style_scale": 1.0 + (enthusiasm * 0.15) + (empathy * 0.1),
    }









