from faster_whisper import WhisperModel
from typing import Optional, Dict
import numpy as np
from config.settings import WHISPER_MODEL, LANGUAGE

class WhisperService:
    def __init__(self):
        self.model: Optional[WhisperModel] = None
        self.model_name = WHISPER_MODEL
        
    def initialize(self):
        if self.model is None:
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8")
    
    def has_speech(self, audio_data: np.ndarray, threshold: float = 0.02) -> bool:
        if len(audio_data) == 0:
            return False
        rms = np.sqrt(np.mean(audio_data**2))
        peak = np.max(np.abs(audio_data))
        return rms > threshold and peak > 0.05
    
    def transcribe(self, audio_data: np.ndarray) -> Dict[str, any]:
        if self.model is None:
            self.initialize()
        
        if len(audio_data) == 0:
            return {
                "text": "",
                "language": LANGUAGE,
                "language_probability": 0.0
            }
        
        if len(audio_data) < 3200:
            return {
                "text": "",
                "language": LANGUAGE,
                "language_probability": 0.0
            }
        
        if not self.has_speech(audio_data):
            return {
                "text": "",
                "language": LANGUAGE,
                "language_probability": 0.0
            }
        
        segments, info = self.model.transcribe(
            audio_data,
            language=None,
            task="transcribe",
            beam_size=5,
            best_of=5,
            vad_filter=True,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                threshold=0.3
            ),
            temperature=0.0,
            compression_ratio_threshold=2.4,
            log_prob_threshold=-1.0,
            no_speech_threshold=0.6,
            condition_on_previous_text=True
        )
        
        detected_language = info.language if hasattr(info, "language") else "unknown"
        language_prob = info.language_probability if hasattr(info, "language_probability") else 0.0
        
        text_parts = []
        for segment in segments:
            no_speech_prob = getattr(segment, "no_speech_prob", 1.0)
            avg_logprob = getattr(segment, "avg_logprob", -10.0)
            
            if (segment.text.strip() and 
                no_speech_prob < 0.5 and
                avg_logprob > -1.5 and
                len(segment.text.strip()) >= 1):
                text_parts.append(segment.text.strip())
        
        full_text = " ".join(text_parts).strip()
        
        if len(full_text) < 3:
            full_text = ""
        
        return {
            "text": full_text,
            "language": detected_language,
            "language_probability": language_prob
        }

