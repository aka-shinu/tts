from typing import Optional, Dict, List, Iterator
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
import torch
from ..config.llm_settings import (
    LLM_MODEL_NAME,
    LLM_DEVICE,
    LLM_ADAPTER_PATH
)
from ..config.quantization_config import create_quantization_config
from .generation_handler import GenerationHandler


class LLMService:
    """Service for managing LLM model lifecycle and text generation"""
    
    def __init__(self):
        self.model: Optional[AutoModelForCausalLM] = None
        self.tokenizer: Optional[AutoTokenizer] = None
        self.generation_handler: Optional[GenerationHandler] = None
        self.model_name = LLM_MODEL_NAME
        self.is_initialized = False
    
    def initialize(self):
        """Initialize model and tokenizer with quantization"""
        if self.is_initialized:
            return
        
        print(f"Loading LLM model: {self.model_name}")
        
        quantization_config = create_quantization_config()
        
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=True
        )
        
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        if not torch.cuda.is_available():
            print("⚠ WARNING: CUDA not available, model will run on CPU (very slow)")
            device_map = "cpu"
        else:
            device_map = LLM_DEVICE if LLM_DEVICE != "auto" else "cuda:0"
            print(f"Using device: {device_map}")
        
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            quantization_config=quantization_config,
            device_map=device_map,
            dtype=torch.float16,
            trust_remote_code=True
        )
        
        if LLM_ADAPTER_PATH:
            print(f"Loading adapter from: {LLM_ADAPTER_PATH}")
            self.model = PeftModel.from_pretrained(self.model, LLM_ADAPTER_PATH)
        
        print(f"Model device: {next(self.model.parameters()).device}")
        print(f"CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA device count: {torch.cuda.device_count()}")
            print(f"Current CUDA device: {torch.cuda.current_device()}")
            print(f"GPU name: {torch.cuda.get_device_name(0)}")
        
        self.generation_handler = GenerationHandler(self.model, self.tokenizer)
        self.is_initialized = True
        
        print("LLM model loaded successfully")
    
    def generate_reply(
        self,
        message: str,
        conversation_history: Optional[List[str]] = None
    ) -> Dict[str, any]:
        """Generate a reply to the given message"""
        if not self.is_initialized:
            self.initialize()
        
        if not self.generation_handler:
            raise RuntimeError("Generation handler not initialized")
        
        return self.generation_handler.generate(message, conversation_history)
    
    def generate_reply_stream(
        self,
        message: str,
        conversation_history: Optional[List[str]] = None
    ) -> Iterator[str]:
        """Generate a streaming reply, yielding tokens as they're produced"""
        if not self.is_initialized:
            self.initialize()
        
        if not self.generation_handler:
            raise RuntimeError("Generation handler not initialized")
        
        return self.generation_handler.generate_stream(message, conversation_history)
    
    def is_ready(self) -> bool:
        """Check if service is ready for generation"""
        return self.is_initialized and self.generation_handler is not None

