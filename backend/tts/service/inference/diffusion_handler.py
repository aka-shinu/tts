from typing import Any
import torch
from ...config.inference_constants import TTS_DIFFUSION_STEPS, TTS_EMBEDDING_SCALE


def create_sampler(tts_model: Any) -> Any:
    import os
    import sys
    
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../StyleTTS2")
    if os.path.exists(styletts_dir):
        sys.path.insert(0, styletts_dir)
    
    from Modules.diffusion.sampler import DiffusionSampler, ADPM2Sampler, KarrasSchedule
    
    sampler = DiffusionSampler(
        tts_model.diffusion.diffusion,
        sampler=ADPM2Sampler(),
        sigma_schedule=KarrasSchedule(sigma_min=0.0001, sigma_max=3.0, rho=9.0),
        clamp=False
    )
    
    return sampler


def run_diffusion(noise: torch.Tensor, embedding: torch.Tensor, sampler: Any, steps: int = TTS_DIFFUSION_STEPS, scale: float = TTS_EMBEDDING_SCALE, features: Any = None) -> torch.Tensor:
    if features is not None:
        s_pred = sampler(
            noise,
            embedding=embedding,
            num_steps=steps,
            embedding_scale=scale,
            features=features
        ).squeeze(0)
    else:
        s_pred = sampler(
            noise,
            embedding=embedding,
            num_steps=steps,
            embedding_scale=scale
        ).squeeze(0)
    
    return s_pred

