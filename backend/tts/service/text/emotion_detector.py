from typing import Dict, Optional, List
import torch


class EmotionDetector:
    """
    Transformer-based emotion detection using DistilRoBERTa.
    Replaces bag-of-words approach with accurate, context-aware emotion classification.
    """
    
    def __init__(self):
        self._classifier = None
        self._model_name = "j-hartmann/emotion-english-distilroberta-base"
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
    
    def _load_model(self):
        """Lazy load the emotion classification model."""
        if self._classifier is None:
            try:
                from transformers import pipeline
                print(f"Loading emotion detection model: {self._model_name}")
                self._classifier = pipeline(
                    "text-classification",
                    model=self._model_name,
                    device=0 if self._device == "cuda" else -1,
                    return_all_scores=True
                )
                print(f"✓ Emotion detection model loaded successfully")
            except Exception as e:
                print(f"Warning: Failed to load emotion model: {e}")
                print("Falling back to basic emotion detection")
                self._classifier = None
    
    def detect_emotions(self, text: str) -> Dict[str, float]:
        """
        Detect emotions in text using DistilRoBERTa.
        
        Args:
            text: Input text to analyze
            
        Returns:
            Dictionary with emotion probabilities (anger, disgust, fear, joy, neutral, sadness, surprise)
        """
        if not text or not text.strip():
            return {
                "anger": 0.0,
                "disgust": 0.0,
                "fear": 0.0,
                "joy": 0.0,
                "neutral": 1.0,
                "sadness": 0.0,
                "surprise": 0.0
            }
        
        self._load_model()
        
        if self._classifier is None:
            return self._fallback_detection(text)
        
        try:
            results = self._classifier(text)
            
            emotion_scores = {}
            for item in results[0]:
                label = item['label'].lower()
                score = item['score']
                emotion_scores[label] = float(score)
            
            return emotion_scores
        except Exception as e:
            print(f"Warning: Emotion detection failed: {e}")
            return self._fallback_detection(text)
    
    def _fallback_detection(self, text: str) -> Dict[str, float]:
        """Fallback to neutral if model fails."""
        return {
            "anger": 0.0,
            "disgust": 0.0,
            "fear": 0.0,
            "joy": 0.0,
            "neutral": 1.0,
            "sadness": 0.0,
            "surprise": 0.0
        }


_emotion_detector_instance: Optional[EmotionDetector] = None


def get_emotion_detector() -> EmotionDetector:
    """Get singleton instance of EmotionDetector."""
    global _emotion_detector_instance
    if _emotion_detector_instance is None:
        _emotion_detector_instance = EmotionDetector()
    return _emotion_detector_instance









