STYLE_EMBEDDING_DIM = 256
STYLE_STRENGTH_MIN = 0.5
STYLE_STRENGTH_MAX = 1.5
STYLE_STRENGTH_DEFAULT = 1.0

REFERENCE_CACHE_SIZE = 10

DEFAULT_SPEAKER_ID = 0
SPEAKER_ID_MIN = 0
SPEAKER_ID_MAX = 585

# Reference audio path for LibriTTS
# Set this to a path to a 3-5 second .wav file of the voice you want to clone
# If None, the system will try to find a default reference audio from the reference_audio folder
import os

# Get base directory (backend folder) - same as tts_settings.py
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
_ref_dir = os.path.join(BASE_DIR, "Models", "LibriTTS", "reference_audio")

# Try to find a default reference audio file
# First, check for saved preferences
_preferences_path = os.path.join(BASE_DIR, "Models", "LibriTTS", "style_preferences.json")
REFERENCE_AUDIO_PATH = "D:\\Lumicod\\Private\\tarini.mp3"
# if os.path.exists(_preferences_path):
#     try:
#         import json
#         with open(_preferences_path, 'r') as f:
#             preferences = json.load(f)
#             saved_path = preferences.get("reference_audio_path")
#             if saved_path and os.path.exists(saved_path):
#                 REFERENCE_AUDIO_PATH = saved_path
#     except Exception:
#         pass

# # If no saved preference, try to find a default reference audio file
# if REFERENCE_AUDIO_PATH is None and os.path.exists(_ref_dir):
#     # Prefer neutral LibriTTS samples (numbered or LibriTTS format names)
#     _preferred_names = [
#         "4077-13754-0000.wav",
#         "1221-135767-0014.wav",
#         "5639-40744-0020.wav",
#         "908-157963-0027.wav",
#         "3.wav",
#         "4.wav",
#         "5.wav"
#     ]
    
#     for name in _preferred_names:
#         _path = os.path.join(_ref_dir, name)
#         if os.path.exists(_path):
#             REFERENCE_AUDIO_PATH = _path
#             print(f"Found preferred reference audio: {os.path.basename(REFERENCE_AUDIO_PATH)}")
#             break
    
#     # If no preferred file found, use any .wav file in the directory
#     if REFERENCE_AUDIO_PATH is None:
#         try:
#             for file in os.listdir(_ref_dir):
#                 if file.endswith('.wav'):
#                     _path = os.path.join(_ref_dir, file)
#                     if os.path.exists(_path):
#                         REFERENCE_AUDIO_PATH = _path
#                         print(f"Found reference audio: {os.path.basename(REFERENCE_AUDIO_PATH)}")
#                         break
#         except Exception as e:
#             print(f"Warning: Could not search reference audio directory: {e}")

# # Log final reference audio path status
# if REFERENCE_AUDIO_PATH:
#     if os.path.exists(REFERENCE_AUDIO_PATH):
#         print(f"✓ Reference audio file ready: {os.path.basename(REFERENCE_AUDIO_PATH)}")
#     else:
#         print(f"⚠ Warning: Reference audio path set but file does not exist: {REFERENCE_AUDIO_PATH}")
#         REFERENCE_AUDIO_PATH = None
# else:
#     print("⚠ No reference audio file found - will use default style from model")

