from typing import Dict, List
import re
from .text_analyzer import detect_sentence_type, detect_emotional_cues, extract_linguistic_features


def analyze_prosody(text: str) -> Dict[str, any]:
    sentence_type = detect_sentence_type(text)
    emotional_cues = detect_emotional_cues(text)
    linguistic_features = extract_linguistic_features(text)
    
    pitch_variation = 1.0
    if sentence_type == "question":
        pitch_variation = 1.15
    elif sentence_type == "exclamation":
        pitch_variation = 1.1
    
    if emotional_cues["enthusiasm"] > 0.3:
        pitch_variation *= 1.1
    
    rhythm_factor = 1.0
    if linguistic_features["avg_sentence_length"] > 15:
        rhythm_factor = 0.95
    elif linguistic_features["avg_sentence_length"] < 8:
        rhythm_factor = 1.05
    
    return {
        "sentence_type": sentence_type,
        "emotional_cues": emotional_cues,
        "linguistic_features": linguistic_features,
        "pitch_variation": pitch_variation,
        "rhythm_factor": rhythm_factor
    }


def detect_emphasis_points(text: str) -> List[int]:
    words = text.split()
    emphasis_indices = []
    
    emphasis_patterns = [
        r'\b(very|really|extremely|absolutely|definitely|certainly)\b',
        r'\b(important|critical|essential|crucial|vital)\b',
        r'\b(amazing|incredible|fantastic|wonderful|excellent)\b'
    ]
    
    for i, word in enumerate(words):
        word_lower = word.lower().strip(".,!?;:")
        for pattern in emphasis_patterns:
            if re.search(pattern, word_lower):
                emphasis_indices.append(i)
                break
    
    if not emphasis_indices and len(words) > 0:
        emphasis_indices.append(0)
    
    return emphasis_indices


def identify_pause_locations(text: str) -> List[int]:
    pause_positions = []
    words = text.split()
    
    comma_positions = []
    for i, word in enumerate(words):
        if "," in word or ";" in word:
            comma_positions.append(i)
    
    sentence_end_positions = []
    for i, word in enumerate(words):
        if any(punct in word for punct in [".", "!", "?"]):
            sentence_end_positions.append(i)
    
    pause_positions = sorted(set(comma_positions + sentence_end_positions))
    
    return pause_positions









