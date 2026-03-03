from typing import List, Optional
from ..config.model_constants import MISTRAL_INST_TEMPLATE, LLAMA_INST_TEMPLATE
from ..config.llm_settings import LLM_MODEL_NAME


def format_mistral_prompt(message: str, conversation_history: Optional[List[str]] = None) -> str:
    system_prompt = (
        "You are a friendly, professional AI assistant. Speak naturally and conversationally with warmth and personality. "
        "Express emotions appropriately - be enthusiastic when helpful, empathetic when understanding concerns, "
        "and genuine in your responses. Use natural speech patterns, contractions, and varied sentence structures. "
        "Avoid sounding robotic or like you're reading from a script. Be personable, engaging, and authentic."
    )
    
    if conversation_history:
        history_text = "\n".join(conversation_history)
        full_message = f"{system_prompt}\n\n{history_text}\n{message}"
    else:
        full_message = f"{system_prompt}\n\n{message}"
    
    return MISTRAL_INST_TEMPLATE.format(message=full_message)


def format_llama_prompt(message: str, conversation_history: Optional[List[str]] = None) -> str:
    system_prompt = (
        "You are a friendly, professional AI assistant. Speak naturally and conversationally with warmth and personality. "
        "Express emotions appropriately - be enthusiastic when helpful, empathetic when understanding concerns, "
        "and genuine in your responses. Use natural speech patterns, contractions, and varied sentence structures. "
        "Avoid sounding robotic or like you're reading from a script. Be personable, engaging, and authentic."
    )
    
    if conversation_history:
        history_text = "\n".join(conversation_history)
        full_message = f"{system_prompt}\n\n{history_text}\n{message}"
    else:
        full_message = f"{system_prompt}\n\n{message}"
    
    return LLAMA_INST_TEMPLATE.format(message=full_message)


def format_prompt(message: str, conversation_history: Optional[List[str]] = None) -> str:
    """Format prompt based on configured model"""
    model_name = LLM_MODEL_NAME.lower()
    
    if "llama" in model_name:
        return format_llama_prompt(message, conversation_history)
    elif "mistral" in model_name:
        return format_mistral_prompt(message, conversation_history)
    else:
        return format_mistral_prompt(message, conversation_history)




