import numpy as np
import os
import shutil
from typing import Optional, Dict
from io import BytesIO
from pydub import AudioSegment
from config.settings import AUDIO_SAMPLE_RATE, FFMPEG_PATH

def find_ffmpeg():
    if FFMPEG_PATH and os.path.exists(FFMPEG_PATH):
        AudioSegment.converter = FFMPEG_PATH
        AudioSegment.ffmpeg = FFMPEG_PATH
        probe_path = FFMPEG_PATH.replace("ffmpeg.exe", "ffprobe.exe").replace("ffmpeg", "ffprobe")
        if os.path.exists(probe_path):
            AudioSegment.ffprobe = probe_path
        return
    
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        AudioSegment.converter = ffmpeg_path
        AudioSegment.ffmpeg = ffmpeg_path
        ffprobe_path = shutil.which("ffprobe")
        if ffprobe_path:
            AudioSegment.ffprobe = ffprobe_path
        else:
            probe_path = ffmpeg_path.replace("ffmpeg", "ffprobe")
            if os.path.exists(probe_path):
                AudioSegment.ffprobe = probe_path
        return
    
    common_paths = [
        "C:\\ffmpeg\\bin\\ffmpeg.exe",
        "C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe",
        "C:\\Program Files (x86)\\ffmpeg\\bin\\ffmpeg.exe",
    ]
    for path in common_paths:
        if os.path.exists(path):
            AudioSegment.converter = path
            AudioSegment.ffmpeg = path
            probe_path = path.replace("ffmpeg.exe", "ffprobe.exe")
            if os.path.exists(probe_path):
                AudioSegment.ffprobe = probe_path
            return
    
    print("Warning: FFmpeg not found. Audio processing may fail.")

find_ffmpeg()

def convert_pcm_to_float(audio_data: bytes, sample_rate: int = AUDIO_SAMPLE_RATE) -> Optional[np.ndarray]:
    try:
        audio_array = np.frombuffer(audio_data, dtype=np.int16)
        audio_float = audio_array.astype(np.float32) / 32768.0
        return audio_float
    except Exception as e:
        print(f"Audio conversion error: {e}")
        return None

def validate_audio_format(audio_data: bytes) -> bool:
    return len(audio_data) > 0

