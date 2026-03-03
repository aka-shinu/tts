from typing import Optional, Dict, Any
import torch
import os
import glob
from ...config.model_constants import STYLETTS2_MODEL_NAME
from ...config.style_constants import REFERENCE_AUDIO_PATH
from ..style.style_extractor import compute_reference_style


class StyleApplier:
    """Handles reference style extraction, caching, and blending."""
    
    def __init__(self, models_dict: Dict[str, Any], device: torch.device):
        self.models_dict = models_dict
        self.device = device
        self._cached_ref_s: Optional[torch.Tensor] = None
        self._cached_ref_audio_path: Optional[str] = None
    
    def precompute_reference_style(self):
        """Precompute reference style ONCE during initialization."""
        if STYLETTS2_MODEL_NAME != "LibriTTS":
            return
        
        ref_s = None
        
        if REFERENCE_AUDIO_PATH:
            if os.path.exists(REFERENCE_AUDIO_PATH):
                if not os.access(REFERENCE_AUDIO_PATH, os.R_OK):
                    print(f"⚠ Warning: Reference audio file exists but is not readable: {REFERENCE_AUDIO_PATH}")
                else:
                    print(f"Loading reference style from: {os.path.basename(REFERENCE_AUDIO_PATH)}")
                    ref_s = compute_reference_style(REFERENCE_AUDIO_PATH, self.models_dict)
                    if ref_s is not None:
                        print(f"✓ Reference style precomputed: {os.path.basename(REFERENCE_AUDIO_PATH)}")
                        print(f"  Shape: {ref_s.shape}")
                        self._cached_ref_s = ref_s.clone().detach()
                        self._cached_ref_audio_path = REFERENCE_AUDIO_PATH
                        return
                    else:
                        print(f"⚠ Warning: Failed to compute reference style from: {os.path.basename(REFERENCE_AUDIO_PATH)}")
                        print(f"  File may be corrupted or in unsupported format")
            else:
                print(f"⚠ Warning: Reference audio file does not exist: {REFERENCE_AUDIO_PATH}")
                print(f"  Please check the file path in style_constants.py or style_preferences.json")
        
        if ref_s is None:
            ref_audio_dir = os.path.join(
                os.path.dirname(__file__),
                "../../../../Models/LibriTTS/reference_audio"
            )
            if os.path.exists(ref_audio_dir):
                wav_files = glob.glob(os.path.join(ref_audio_dir, "*.wav"))
                if wav_files:
                    for wav_file in wav_files:
                        print(f"Loading reference style from: {os.path.basename(wav_file)}")
                        ref_s = compute_reference_style(wav_file, self.models_dict)
                        if ref_s is not None:
                            print(f"✓ Reference style precomputed: {os.path.basename(wav_file)}")
                            print(f"  Shape: {ref_s.shape}")
                            self._cached_ref_s = ref_s.clone().detach()
                            self._cached_ref_audio_path = wav_file
                            return
        
        if ref_s is None:
            print("⚠ No reference audio found. Creating default reference style from model...")
            try:
                tts_model = self.models_dict["tts_model"]
                tts_model_dict = tts_model if isinstance(tts_model, dict) else None
                
                if tts_model_dict and "style_encoder" in tts_model_dict and "predictor_encoder" in tts_model_dict:
                    default_mel = torch.zeros(1, 80, 100).to(self.device)
                    with torch.no_grad():
                        ref_s_style = tts_model_dict["style_encoder"](default_mel.unsqueeze(1))
                        ref_s_pred = tts_model_dict["predictor_encoder"](default_mel.unsqueeze(1))
                        ref_s = torch.cat([ref_s_style, ref_s_pred], dim=1)
                        print("✓ Default reference style precomputed from model")
                        print(f"  Shape: {ref_s.shape}")
                        self._cached_ref_s = ref_s.clone().detach()
                        self._cached_ref_audio_path = "default"
                        return
                else:
                    ref_s = torch.zeros(1, 256).to(self.device)
                    print("⚠ Using zero tensor as fallback")
                    self._cached_ref_s = ref_s.clone().detach()
                    self._cached_ref_audio_path = "zero"
            except Exception as e:
                print(f"✗ Error creating default reference style: {e}")
                ref_s = torch.zeros(1, 256).to(self.device)
                self._cached_ref_s = ref_s.clone().detach()
                self._cached_ref_audio_path = "zero"
    
    def get_reference_style(self) -> torch.Tensor:
        """Get precomputed reference style."""
        if self._cached_ref_s is None:
            print("⚠ Warning: Reference style not precomputed, computing now...")
            self.precompute_reference_style()
        
        return self._cached_ref_s.clone()
    
    def prepare_style_for_diffusion(self, ref_s: torch.Tensor) -> torch.Tensor:
        """Ensure ref_s has correct shape [1, 256] for diffusion."""
        if ref_s.dim() == 2:
            if ref_s.size(0) != 1:
                ref_s = ref_s[:1] if ref_s.size(0) > 1 else ref_s.unsqueeze(0)
            if ref_s.size(1) != 256:
                if ref_s.size(1) > 256:
                    ref_s = ref_s[:, :256]
                else:
                    padding = torch.zeros(1, 256 - ref_s.size(1)).to(self.device)
                    ref_s = torch.cat([ref_s, padding], dim=1)
        elif ref_s.dim() == 1:
            ref_s = ref_s.unsqueeze(0)
            if ref_s.size(1) != 256:
                if ref_s.size(1) > 256:
                    ref_s = ref_s[:, :256]
                else:
                    padding = torch.zeros(1, 256 - ref_s.size(1)).to(self.device)
                    ref_s = torch.cat([ref_s, padding], dim=1)
        
        return ref_s
    
    def blend_styles(
        self,
        s_pred: torch.Tensor,
        ref_s: torch.Tensor,
        alpha: float,
        beta: float,
        emotion_data: Dict[str, float] = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Blend predicted style with reference style, optionally with emotion.
        Uses emotion-adaptive blending for professional context.
        
        Args:
            s_pred: Predicted style tensor
            ref_s: Reference style tensor
            alpha: Reference style blending factor
            beta: Style embedding blending factor
            emotion_data: Optional emotion data for emotional modulation
            
        Returns:
            Tuple of (blended_ref, blended_s)
        """
        from ..prosody.emotion_applier import enhance_style_for_emotion
        
        if emotion_data:
            total_emotion = sum([
                emotion_data.get("confidence", 0.0),
                emotion_data.get("warmth", 0.0),
                emotion_data.get("empathy", 0.0),
                emotion_data.get("emphasis", 0.0),
                emotion_data.get("enthusiasm", 0.0)
            ])
            
            if total_emotion > 0.3:
                adaptive_alpha = max(0.35, alpha - 0.15)
                adaptive_beta = min(0.85, beta + 0.15)
            elif total_emotion > 0.15:
                adaptive_alpha = max(0.40, alpha - 0.10)
                adaptive_beta = min(0.80, beta + 0.10)
            else:
                adaptive_alpha = alpha
                adaptive_beta = beta
            
            return enhance_style_for_emotion(ref_s, s_pred, emotion_data, adaptive_alpha, adaptive_beta)
        
        s = s_pred[:, 128:]
        ref = s_pred[:, :128]
        
        ref = alpha * ref + (1 - alpha) * ref_s[:, :128]
        s = beta * s + (1 - beta) * ref_s[:, 128:]
        
        return ref, s
