from typing import Dict
import re
from .emotion_detector import get_emotion_detector
from ...config.emotion_mapping_constants import (
    JOY_TO_CONFIDENCE, JOY_TO_WARMTH, JOY_TO_EMPATHY, JOY_TO_EMPHASIS, JOY_TO_ENTHUSIASM,
    NEUTRAL_TO_CONFIDENCE, NEUTRAL_TO_WARMTH, NEUTRAL_TO_EMPATHY, NEUTRAL_TO_NEUTRAL,
    SADNESS_TO_EMPATHY, SADNESS_TO_CONCERN, SADNESS_TO_WARMTH,
    ANGER_TO_EMPHASIS, ANGER_TO_CONCERN, ANGER_TO_CONFIDENCE, ANGER_REDUCE_WARMTH,
    FEAR_TO_CONCERN, FEAR_TO_EMPATHY, FEAR_TO_EMPHASIS,
    SURPRISE_TO_EMPHASIS, SURPRISE_TO_CONFIDENCE, SURPRISE_TO_ENTHUSIASM,
    DISGUST_TO_CONCERN, DISGUST_TO_NEUTRAL, DISGUST_REDUCE_WARMTH,
    ENTHUSIASM_FROM_WARMTH_CONFIDENCE,
    NEUTRAL_FROM_LOW_EMOTION,
    EXCLAMATION_EMPHASIS_BOOST, EXCLAMATION_WARMTH_BOOST,
    QUESTION_CONCERN_BOOST, QUESTION_EMPATHY_BOOST
)


def detect_sentence_type(text: str) -> str:
    text = text.strip()
    if not text:
        return "statement"
    
    if text.endswith("?"):
        return "question"
    elif text.endswith("!"):
        return "exclamation"
    else:
        return "statement"


def detect_emotional_cues(text: str) -> Dict[str, float]:
    """
    Detect emotional cues from text using DistilRoBERTa transformer model.
    Maps 7 basic emotions to professional tone parameters for business meetings.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Dictionary with professional tone parameters (confidence, warmth, empathy, emphasis, concern, neutral, enthusiasm)
    """
    if not text or not text.strip():
        return {
            "confidence": 0.3,
            "warmth": 0.2,
            "empathy": 0.2,
            "emphasis": 0.1,
            "concern": 0.0,
            "neutral": 0.8,
            "enthusiasm": 0.1
        }
    
    detector = get_emotion_detector()
    raw_emotions = detector.detect_emotions(text)
    
    joy = raw_emotions.get("joy", 0.0)
    neutral = raw_emotions.get("neutral", 0.0)
    sadness = raw_emotions.get("sadness", 0.0)
    anger = raw_emotions.get("anger", 0.0)
    fear = raw_emotions.get("fear", 0.0)
    surprise = raw_emotions.get("surprise", 0.0)
    disgust = raw_emotions.get("disgust", 0.0)
    
    confidence = (
        joy * JOY_TO_CONFIDENCE +
        neutral * NEUTRAL_TO_CONFIDENCE +
        surprise * SURPRISE_TO_CONFIDENCE +
        anger * ANGER_TO_CONFIDENCE
    )
    
    warmth = (
        joy * JOY_TO_WARMTH +
        neutral * NEUTRAL_TO_WARMTH +
        sadness * SADNESS_TO_WARMTH -
        anger * ANGER_REDUCE_WARMTH -
        disgust * DISGUST_REDUCE_WARMTH
    )
    
    empathy = (
        sadness * SADNESS_TO_EMPATHY +
        fear * FEAR_TO_EMPATHY +
        neutral * NEUTRAL_TO_EMPATHY +
        joy * JOY_TO_EMPATHY
    )
    
    emphasis = (
        surprise * SURPRISE_TO_EMPHASIS +
        anger * ANGER_TO_EMPHASIS +
        joy * JOY_TO_EMPHASIS +
        fear * FEAR_TO_EMPHASIS
    )
    
    concern = (
        fear * FEAR_TO_CONCERN +
        sadness * SADNESS_TO_CONCERN +
        anger * ANGER_TO_CONCERN +
        disgust * DISGUST_TO_CONCERN
    )
    
    neutral_score = (
        neutral * NEUTRAL_TO_NEUTRAL +
        disgust * DISGUST_TO_NEUTRAL +
        (1.0 - max(joy, sadness, anger, fear, surprise, disgust)) * NEUTRAL_FROM_LOW_EMOTION
    )
    
    enthusiasm = (
        joy * JOY_TO_ENTHUSIASM +
        surprise * SURPRISE_TO_ENTHUSIASM +
        (warmth + confidence) * ENTHUSIASM_FROM_WARMTH_CONFIDENCE
    )
    
    has_exclamation = "!" in text
    has_question = "?" in text
    
    if has_exclamation:
        emphasis = min(emphasis + EXCLAMATION_EMPHASIS_BOOST, 1.0)
        warmth = min(warmth + EXCLAMATION_WARMTH_BOOST, 1.0)
    
    if has_question:
        concern = min(concern + QUESTION_CONCERN_BOOST, 1.0)
        empathy = min(empathy + QUESTION_EMPATHY_BOOST, 1.0)
    
    return {
        "confidence": min(max(confidence, 0.0), 1.0),
        "warmth": min(max(warmth, 0.0), 1.0),
        "empathy": min(max(empathy, 0.0), 1.0),
        "emphasis": min(max(emphasis, 0.0), 1.0),
        "concern": min(max(concern, 0.0), 1.0),
        "neutral": min(max(neutral_score, 0.0), 1.0),
        "enthusiasm": min(max(enthusiasm, 0.0), 1.0)
    }


def extract_linguistic_features(text: str) -> Dict[str, any]:
    words = text.split()
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    has_question = "?" in text
    has_exclamation = "!" in text
    has_comma = "," in text
    
    avg_sentence_length = sum(len(s.split()) for s in sentences) / max(len(sentences), 1)
    
    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "avg_sentence_length": avg_sentence_length,
        "has_question": has_question,
        "has_exclamation": has_exclamation,
        "has_comma": has_comma
    }

