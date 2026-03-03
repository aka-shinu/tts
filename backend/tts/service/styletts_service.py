from typing import Optional, Dict, Any, Generator, List
import torch
import numpy as np
import os
import sys
import random
from ..config.tts_settings import (
    TTS_MODEL_PATH,
    TTS_DEVICE,
    TTS_LAZY_LOAD,
    STYLETTS2_DIR
)
from ..config.model_constants import STYLETTS2_MODEL_NAME
from .inference_handler import InferenceHandler
from .audio_processor import (
    ensure_mono,
    apply_peak_normalization,
    clean_audio_artifacts,
    audio_to_wav_bytes,
    apply_fade_out,
    normalize_audio,
)
from .audio.start_enhancer import enhance_audio_start
from .audio.end_enhancer import enhance_audio_end
from .audio.enhanced_quality import enhance_audio_quality, normalize_lufs
from .model.model_loader import load_asr_models, load_f0_models, load_plbert
from .model.libritts_loader import load_libritts_config, load_libritts_checkpoint, get_libritts_paths
from .model.model_builder import build_tts_model, move_to_device, load_checkpoint
from ..config.audio_constants import AUDIO_SAMPLE_RATE
from ..config.quality_constants import PEAK_NORMALIZATION_TARGET


class StyleTTSService:
    """Service for managing StyleTTS 2 model lifecycle and audio synthesis"""
    
    def __init__(self):
        self.model = None
        self.inference_handler: Optional[InferenceHandler] = None
        self.model_path = TTS_MODEL_PATH
        self.is_initialized = False
    
    def initialize(self):
        """Initialize StyleTTS 2 model"""
        if self.is_initialized:
            return
        
        print("Loading StyleTTS 2 model...")
        
        # Set deterministic seeds ONCE at service initialization
        # This ensures the same text always produces the same audio, even after restarts
        import torch
        import numpy as np
        import random
        seed = 42
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        np.random.seed(seed)
        random.seed(seed)
        # Enable deterministic operations
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        print(f"✓ Deterministic mode enabled (seed={seed})")
        
        if not torch.cuda.is_available():
            print("⚠ WARNING: CUDA not available, TTS will run on CPU (very slow)")
            device = "cpu"
        else:
            device = TTS_DEVICE if TTS_DEVICE != "auto" else "cuda:0"
            print(f"Using device: {device}")
        
        try:
            models_dict = self._load_model(device)
            self.model = models_dict
            self.inference_handler = InferenceHandler(models_dict)
            self.is_initialized = True
            print("StyleTTS 2 model loaded successfully")
        except (FileNotFoundError, ImportError) as e:
            print(f"⚠ StyleTTS 2 setup incomplete: {e}")
            print("   Please follow the setup instructions in STYLETTS2_SETUP.md")
            self.is_initialized = False
        except Exception as e:
            print(f"⚠ Error loading StyleTTS 2: {e}")
            import traceback
            traceback.print_exc()
            self.is_initialized = False
    
    def _load_model(self, device: str) -> Dict[str, Any]:
        if not os.path.exists(STYLETTS2_DIR):
            raise FileNotFoundError(
                f"StyleTTS 2 directory not found at {STYLETTS2_DIR}. "
                f"Please clone the repository: git clone https://github.com/yl4579/StyleTTS2.git {STYLETTS2_DIR}"
            )
        
        sys.path.insert(0, STYLETTS2_DIR)
        
        try:
            espeak_dll = r"C:\Program Files\eSpeak NG\libespeak-ng.dll"
            if os.path.exists(espeak_dll):
                os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeak_dll
            
            import phonemizer
            global_phonemizer = phonemizer.backend.EspeakBackend(
                language='en-us', 
                preserve_punctuation=True, 
                with_stress=True
            )
            from text_utils import TextCleaner
            global_text_cleaner = TextCleaner()
        except ImportError as e:
            raise ImportError(
                f"Failed to import StyleTTS 2 modules: {e}. "
                f"Make sure StyleTTS 2 is properly installed and all dependencies are available."
            )
        
        if not TTS_MODEL_PATH or not os.path.exists(TTS_MODEL_PATH):
            raise FileNotFoundError(
                f"Model directory not found at {TTS_MODEL_PATH}. "
                f"Please download and extract the pre-trained models."
            )
        
        print("Loading StyleTTS 2 components...")
        
        libritts_paths = get_libritts_paths(TTS_MODEL_PATH)
        full_structure_asr = os.path.join(TTS_MODEL_PATH, "ASR", "best_model.pth.tar")
        full_structure_tts = os.path.join(TTS_MODEL_PATH, "TTS", "best_model.pth.tar")
        
        if os.path.exists(libritts_paths["checkpoint_path"]) and os.path.exists(libritts_paths["config_path"]):
            print(f"Detected {STYLETTS2_MODEL_NAME} model structure")
            config = load_libritts_config(TTS_MODEL_PATH)
            
            ASR_path = config.get("ASR_path", "Utils/ASR/epoch_00080.pth")
            ASR_config = config.get("ASR_config", "Utils/ASR/config.yml")
            F0_path = config.get("F0_path", "Utils/JDC/bst.t7")
            PLBERT_dir = config.get("PLBERT_dir", "Utils/PLBERT/")
            
            if not os.path.isabs(ASR_path):
                ASR_path = os.path.join(STYLETTS2_DIR, ASR_path)
            if not os.path.isabs(ASR_config):
                ASR_config = os.path.join(STYLETTS2_DIR, ASR_config)
            if not os.path.isabs(F0_path):
                F0_path = os.path.join(STYLETTS2_DIR, F0_path)
            if not os.path.isabs(PLBERT_dir):
                PLBERT_dir = os.path.join(STYLETTS2_DIR, PLBERT_dir)
            
            print("Loading ASR models...")
            ASR_models = load_asr_models(ASR_path, ASR_config)
            
            print("Loading F0 models...")
            F0_models = load_f0_models(F0_path)
            
            print("Loading PLBERT...")
            plbert = load_plbert(PLBERT_dir)
            
            model_params = config.get("model_params", {})
            tts_model = build_tts_model(model_params, ASR_models, F0_models, plbert)
            
            models_dict = {
                "tts_model": tts_model,
                "ASR_models": ASR_models,
                "F0_models": F0_models,
                "plbert": plbert,
                "config": config,
                "device": device,
                "phonemizer": global_phonemizer,
                "text_cleaner": global_text_cleaner
            }
            
            models_dict = move_to_device(models_dict, device)
            
            print("Loading TTS checkpoint...")
            checkpoint = load_libritts_checkpoint(libritts_paths["checkpoint_path"], device)
            models_dict = load_checkpoint(models_dict, checkpoint)
        elif os.path.exists(full_structure_asr) and os.path.exists(full_structure_tts):
            print("Detected full model structure (ASR/F0/PLBERT/TTS)")
            
            try:
                config = load_libritts_config(TTS_MODEL_PATH)
            except FileNotFoundError:
                config_path = os.path.join(STYLETTS2_DIR, "Configs", "config.yml")
                if os.path.exists(config_path):
                    import yaml
                    with open(config_path, "r") as f:
                        config = yaml.safe_load(f)
                else:
                    raise FileNotFoundError(f"Config file not found. Expected at: {config_path}")
            
            model_config = config.get("model", {})
            
            ASR_path = os.path.join(TTS_MODEL_PATH, "ASR", "best_model.pth.tar")
            ASR_config_path = os.path.join(TTS_MODEL_PATH, "ASR", "config.yaml")
            F0_path = os.path.join(TTS_MODEL_PATH, "F0", "best_model.pth.tar")
            BERT_path = os.path.join(TTS_MODEL_PATH, "PLBERT", "step_1000000.t7")
            tts_path = os.path.join(TTS_MODEL_PATH, "TTS", "best_model.pth.tar")
            
            print("Loading ASR models...")
            ASR_models = load_asr_models(ASR_path, ASR_config_path)
            
            print("Loading F0 models...")
            F0_models = load_f0_models(F0_path)
            
            print("Loading PLBERT...")
            plbert = load_plbert(BERT_path)
            
            print("Building TTS model...")
            tts_model = build_tts_model(model_config, ASR_models, F0_models, plbert)
            
            models_dict = {
                "tts_model": tts_model,
                "ASR_models": ASR_models,
                "F0_models": F0_models,
                "plbert": plbert,
                "config": config,
                "device": device,
                "phonemizer": global_phonemizer,
                "text_cleaner": global_text_cleaner
            }
            
            models_dict = move_to_device(models_dict, device)
            
            print("Loading TTS checkpoint...")
            checkpoint = torch.load(tts_path, map_location=device, weights_only=False)
            if isinstance(tts_model, dict):
                for key in tts_model:
                    if key in checkpoint.get("model", checkpoint):
                        tts_model[key].load_state_dict(checkpoint["model"][key])
            else:
                tts_model.load_state_dict(checkpoint["model"])
                tts_model.eval()
        else:
            libritts_checkpoint = libritts_paths["checkpoint_path"]
            libritts_config = libritts_paths["config_path"]
            raise FileNotFoundError(
                f"Model files not found. Expected one of:\n"
                f"  - LibriTTS: {libritts_checkpoint} and {libritts_config}\n"
                f"  - Full structure: {full_structure_asr} and {full_structure_tts}\n"
                f"Please download the models from Hugging Face:\n"
                f"  LibriTTS: https://huggingface.co/yl4579/StyleTTS2-LibriTTS"
            )
        
        print("StyleTTS 2 models loaded successfully")
        return models_dict
    
    def synthesize(
        self,
        text: str
    ) -> Optional[bytes]:
        """
        Synthesize audio from text (returns all chunks as single WAV for compatibility).
        
        Args:
            text: Input text to synthesize
            
        Returns:
            WAV audio bytes, or None if synthesis fails
        """
        # Collect all chunks and return as single WAV for backward compatibility
        all_chunks = list(self.synthesize_stream(text))
        if not all_chunks:
            return None
        
        # Simple concatenation of already-processed chunks
        combined = np.concatenate(all_chunks)
        return audio_to_wav_bytes(combined)
    
    def synthesize_stream(
        self,
        text: str
    ) -> Generator[np.ndarray, None, None]:
        """
        Stream audio chunks from text - each chunk is processed individually.
        No concatenation - chunks are yielded one by one for streaming.
        
        Args:
            text: Input text to synthesize
            
        Yields:
            Processed audio arrays, one per sentence/chunk
        """
        if not self.is_initialized:
            if not TTS_LAZY_LOAD:
                raise RuntimeError("TTS service not initialized")
            self.initialize()
        
        if not self.inference_handler:
            return
        
        try:
            # Get individual chunks from inference handler (no concatenation)
            for chunk_idx, chunk_audio in enumerate(self.inference_handler.synthesize_chunks(text)):
                if chunk_audio is None or len(chunk_audio) == 0:
                    continue
                
                # Process each chunk individually with enhancers
                processed = self._process_audio_chunk(chunk_audio, chunk_idx)
                if len(processed) > 0:
                    yield processed
                    
        except Exception as e:
            print(f"Error synthesizing audio: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_audio_chunk(self, audio_array: np.ndarray, chunk_idx: int) -> np.ndarray:
        """
        Process a single audio chunk through enhancement pipeline.
        Each chunk gets its own debug folder for isolation.
        
        Args:
            audio_array: Raw audio array from synthesis
            chunk_idx: Index of this chunk (for debug folder naming)
            
        Returns:
            Processed audio array with enhanced quality
        """
        if len(audio_array) == 0:
            return audio_array
        
        audio_array = ensure_mono(audio_array)
        
        rms = np.sqrt(np.mean(audio_array**2))
        if rms < 0.001:
            return np.array([], dtype=np.float32)
        
        # DEBUG: Save audio at each stage in per-chunk folder
        DEBUG_AUDIO = True
        debug_dir = None
        if DEBUG_AUDIO:
            import soundfile as sf
            debug_dir = os.path.join(os.path.dirname(__file__), "debug_audio", f"chunk_{chunk_idx:02d}")
            os.makedirs(debug_dir, exist_ok=True)
            sf.write(os.path.join(debug_dir, "0_raw_from_model.wav"), audio_array, AUDIO_SAMPLE_RATE)
            print(f"[DEBUG] Chunk {chunk_idx}: Saved raw audio")
        
        # Step 1: Minimal artifact cleanup
        audio_array = clean_audio_artifacts(audio_array, sample_rate=AUDIO_SAMPLE_RATE)
        
        if DEBUG_AUDIO:
            sf.write(os.path.join(debug_dir, "1_after_cleanup.wav"), audio_array, AUDIO_SAMPLE_RATE)
        
        # Step 2: Smooth fade-out at end (raised cosine, 100ms)
        audio_array = enhance_audio_end(
            audio_array, 
            sample_rate=AUDIO_SAMPLE_RATE,
            fade_ms=100
        )
        
        if DEBUG_AUDIO:
            sf.write(os.path.join(debug_dir, "2_after_end_enhance.wav"), audio_array, AUDIO_SAMPLE_RATE)
        
        # Step 3: Smooth fade-in at start (raised cosine + lead silence)
        audio_array = enhance_audio_start(
            audio_array,
            sample_rate=AUDIO_SAMPLE_RATE,
            add_silence=True,
            fade_ms=20
        )
        
        if DEBUG_AUDIO:
            sf.write(os.path.join(debug_dir, "3_after_start_enhance.wav"), audio_array, AUDIO_SAMPLE_RATE)
        
        # Step 4: Quality enhancement (LUFS normalization only)
        audio_array = enhance_audio_quality(
            audio_array,
            sample_rate=AUDIO_SAMPLE_RATE,
            normalize=True,
            spectral_enhance=False,
            soft_limit=True
        )
        
        if DEBUG_AUDIO:
            sf.write(os.path.join(debug_dir, "4_final.wav"), audio_array, AUDIO_SAMPLE_RATE)
            print(f"[DEBUG] Chunk {chunk_idx}: All stages saved to {debug_dir}")
        
        return audio_array
    
    def is_ready(self) -> bool:
        """Check if service is ready for synthesis"""
        return self.is_initialized and self.inference_handler is not None

