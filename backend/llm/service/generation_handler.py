from typing import Dict, Optional, List, Iterator
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer
import torch
import threading
from ..config.model_constants import (
    MAX_NEW_TOKENS,
    TEMPERATURE,
    TOP_P,
    DO_SAMPLE,
    REPETITION_PENALTY
)
from .prompt_formatter import format_prompt


class GenerationHandler:
    """Handle text generation with configured parameters"""
    
    def __init__(self, model, tokenizer):
        self.model = model
        self.tokenizer = tokenizer
    
    def generate(
        self,
        message: str,
        conversation_history: Optional[List[str]] = None,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        do_sample: bool = DO_SAMPLE,
        repetition_penalty: float = REPETITION_PENALTY
    ) -> Dict[str, any]:
        """Generate text response with specified parameters"""
        print("GenerationHandler: Formatting prompt...")
        prompt = format_prompt(message, conversation_history)
        
        print("GenerationHandler: Tokenizing input...")
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        print(f"GenerationHandler: Input shape: {inputs['input_ids'].shape}")
        
        print("GenerationHandler: Starting model generation...")
        model_device = next(self.model.parameters()).device
        input_device = inputs['input_ids'].device
        print(f"GenerationHandler: Model device: {model_device}")
        print(f"GenerationHandler: Input device: {input_device}")
        
        if str(model_device) == "cpu":
            print("⚠ WARNING: Model is on CPU! Generation will be very slow.")
            print("   Consider checking CUDA installation and device_map setting.")
        
        import time
        start_time = time.time()
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=temperature,
                top_p=top_p,
                do_sample=do_sample,
                repetition_penalty=repetition_penalty,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        elapsed = time.time() - start_time
        print(f"GenerationHandler: Generation took {elapsed:.2f} seconds")
        print(f"GenerationHandler: Generation complete, output shape: {outputs.shape}")
        
        print("GenerationHandler: Decoding output...")
        generated_text = self.tokenizer.decode(
            outputs[0][inputs["input_ids"].shape[1]:],
            skip_special_tokens=True
        )
        print(f"GenerationHandler: Decoded text length: {len(generated_text)}")
        
        return {
            "text": generated_text.strip(),
            "prompt": prompt
        }
    
    def generate_stream(
        self,
        message: str,
        conversation_history: Optional[List[str]] = None,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        do_sample: bool = DO_SAMPLE,
        repetition_penalty: float = REPETITION_PENALTY
    ) -> Iterator[str]:
        """Generate text stream, yielding tokens as they're produced"""
        prompt = format_prompt(message, conversation_history)
        
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        
        streamer = TextIteratorStreamer(
            self.tokenizer,
            skip_prompt=True,
            skip_special_tokens=True
        )
        
        generation_kwargs = {
            **inputs,
            "max_new_tokens": max_new_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "do_sample": do_sample,
            "repetition_penalty": repetition_penalty,
            "pad_token_id": self.tokenizer.eos_token_id,
            "streamer": streamer
        }
        
        def generate_with_no_grad():
            with torch.no_grad():
                self.model.generate(**generation_kwargs)
        
        generation_thread = threading.Thread(
            target=generate_with_no_grad
        )
        generation_thread.start()
        
        token_count = 0
        for token in streamer:
            token_count += 1
            if token_count % 10 == 0:
                print(f"Streaming: yielded {token_count} tokens so far...")
            yield token
        
        print(f"Streaming complete: total {token_count} tokens yielded")

