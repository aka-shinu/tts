from transformers import BitsAndBytesConfig
import torch
from .llm_settings import (
    LLM_USE_4BIT,
    LLM_COMPUTE_DTYPE,
    LLM_LOAD_IN_4BIT
)


def create_quantization_config() -> BitsAndBytesConfig:
    """Create BitsAndBytesConfig for 4-bit quantization"""
    compute_dtype_map = {
        "float16": torch.float16,
        "bfloat16": torch.bfloat16,
        "float32": torch.float32
    }
    
    compute_dtype = compute_dtype_map.get(LLM_COMPUTE_DTYPE, torch.float16)
    
    return BitsAndBytesConfig(
        load_in_4bit=LLM_LOAD_IN_4BIT,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype
    )

