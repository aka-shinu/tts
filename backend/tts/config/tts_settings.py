import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
STYLETTS2_DIR = os.path.join(BASE_DIR, "StyleTTS2")
MODELS_DIR = os.path.join(BASE_DIR, "Models")

TTS_MODEL_PATH = MODELS_DIR if os.path.exists(MODELS_DIR) else None
TTS_DEVICE = "cuda:0"
TTS_LAZY_LOAD = False
TTS_VOICE_STYLE = "default"
TTS_SPEAKER_ID = None

