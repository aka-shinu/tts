from typing import Dict, Any
import os
import yaml
from ...config.tts_settings import STYLETTS2_DIR
from ...config.model_constants import STYLETTS2_MODEL_NAME


def load_libritts_config(model_path: str) -> Dict[str, Any]:
    config_path = os.path.join(model_path, STYLETTS2_MODEL_NAME, "config.yml")
    
    if not os.path.exists(config_path):
        config_path = os.path.join(STYLETTS2_DIR, "Configs", f"config_{STYLETTS2_MODEL_NAME.lower()}.yml")
    
    if not os.path.exists(config_path):
        config_path = os.path.join(STYLETTS2_DIR, "Configs", "config.yml")
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"LibriTTS config file not found. Expected at: {config_path}")
    
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    
    return config


def load_libritts_checkpoint(checkpoint_path: str, device: str) -> Dict[str, Any]:
    import torch
    
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    
    params = checkpoint.get("net", checkpoint.get("model", checkpoint))
    
    return params


def get_libritts_paths(model_path: str) -> Dict[str, str]:
    libritts_dir = os.path.join(model_path, STYLETTS2_MODEL_NAME)
    
    checkpoint_path = os.path.join(libritts_dir, "epochs_2nd_00020.pth")
    config_path = os.path.join(libritts_dir, "config.yml")
    
    nested_libritts_dir = os.path.join(libritts_dir, "Models", STYLETTS2_MODEL_NAME)
    nested_checkpoint = os.path.join(nested_libritts_dir, "epochs_2nd_00020.pth")
    nested_config = os.path.join(nested_libritts_dir, "config.yml")
    
    if not os.path.exists(checkpoint_path) and os.path.exists(nested_checkpoint):
        checkpoint_path = nested_checkpoint
        config_path = nested_config
        libritts_dir = nested_libritts_dir
    
    if not os.path.exists(checkpoint_path):
        checkpoint_path = os.path.join(libritts_dir, "epoch_2nd_00100.pth")
        if not os.path.exists(checkpoint_path) and os.path.exists(nested_libritts_dir):
            checkpoint_path = os.path.join(nested_libritts_dir, "epoch_2nd_00100.pth")
            if os.path.exists(checkpoint_path):
                config_path = nested_config
                libritts_dir = nested_libritts_dir
    
    return {
        "checkpoint_path": checkpoint_path,
        "config_path": config_path,
        "libritts_dir": libritts_dir
    }

