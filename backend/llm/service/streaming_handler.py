from typing import Optional, List, Iterator
from transformers import TextIteratorStreamer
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


class StreamingHandler:
    """Handle streaming text generation with token-by-token output"""
    
    def __init__(self, model, tokenizer):
        self.model = model
        self.tokenizer = tokenizer
    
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
        
        generation_thread = threading.Thread(
            target=self.model.generate,
            kwargs=generation_kwargs
        )
        generation_thread.start()
        
        accumulated_text = ""
        for token in streamer:
            accumulated_text += token
            yield token











