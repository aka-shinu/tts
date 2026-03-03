from typing import Dict, Any
import os
import sys
import torch
from munch import Munch


def build_tts_model(model_config: Dict[str, Any], asr_models: Dict[str, Any], f0_models: Dict[str, Any], plbert: Any) -> Dict[str, Any]:
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
    if os.path.exists(styletts_dir):
        sys.path.insert(0, styletts_dir)
    
    from models import build_model
    from utils import recursive_munch
    
    if isinstance(model_config, dict):
        model_params = recursive_munch(model_config)
    else:
        model_params = model_config
    
    tts_model = build_model(model_params, asr_models, f0_models, plbert)
    
    return tts_model


def move_to_device(models_dict: Dict[str, Any], device: str) -> Dict[str, Any]:
    tts_model = models_dict["tts_model"]
    
    _ = [tts_model[key].to(device) for key in tts_model]
    _ = [tts_model[key].eval() for key in tts_model]
    
    models_dict["tts_model"] = tts_model
    
    return models_dict


def load_checkpoint(models_dict: Dict[str, Any], checkpoint: Dict[str, Any]) -> Dict[str, Any]:
    tts_model = models_dict["tts_model"]
    params = checkpoint.get("net", checkpoint.get("model", checkpoint))
    
    for key in tts_model:
        if key in params:
            try:
                tts_model[key].load_state_dict(params[key])
            except Exception:
                from collections import OrderedDict
                state_dict = params[key]
                new_state_dict = OrderedDict()
                for k, v in state_dict.items():
                    name = k[7:] if k.startswith("module.") else k
                    new_state_dict[name] = v
                tts_model[key].load_state_dict(new_state_dict)
    
    models_dict["tts_model"] = tts_model
    
    return models_dict









