import re
from .text.text_analyzer import detect_sentence_type, detect_emotional_cues


def enhance_text_for_speech(text: str) -> str:
    if not text:
        return text
    
    enhanced = text
    
    enhanced = re.sub(r'\b(hello|hi|hey)\b', r'\1!', enhanced, flags=re.IGNORECASE)
    enhanced = re.sub(r'\b(thanks|thank you)\b', r'\1!', enhanced, flags=re.IGNORECASE)
    enhanced = re.sub(r'\b(please)\b', r'\1,', enhanced, flags=re.IGNORECASE)
    enhanced = re.sub(r'\b(well|so|now|actually)\b', r'\1,', enhanced, flags=re.IGNORECASE)
    enhanced = re.sub(r'\?+', '?', enhanced)
    enhanced = re.sub(r'!+', '!', enhanced)
    enhanced = re.sub(r'\.{3,}', '...', enhanced)
    
    sentence_type = detect_sentence_type(enhanced)
    emotional_cues = detect_emotional_cues(enhanced)
    
    if sentence_type == "question" and not enhanced.endswith("?"):
        enhanced = enhanced.rstrip(".!") + "?"
    
    if emotional_cues["enthusiasm"] > 0.5 and not enhanced.endswith("!"):
        if enhanced.endswith("."):
            enhanced = enhanced[:-1] + "!"
    
    return enhanced

