from typing import Dict, Any
import os
import sys


def load_asr_models(asr_path: str, asr_config_path: str) -> Dict[str, Any]:
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
    if os.path.exists(styletts_dir):
        sys.path.insert(0, styletts_dir)
    
    from models import load_ASR_models
    
    ASR_models = load_ASR_models(asr_path, asr_config_path)
    
    return ASR_models


def load_f0_models(f0_path: str) -> Dict[str, Any]:
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
    if os.path.exists(styletts_dir):
        sys.path.insert(0, styletts_dir)
    
    from models import load_F0_models
    
    F0_models = load_F0_models(f0_path)
    
    return F0_models


def load_plbert(bert_path: str) -> Any:
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
    if os.path.exists(styletts_dir):
        sys.path.insert(0, styletts_dir)
    
    from Utils.PLBERT.util import load_plbert
    
    plbert = load_plbert(bert_path)
    
    return plbert









