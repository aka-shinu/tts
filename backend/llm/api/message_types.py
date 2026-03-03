from ..config.model_constants import (
    MESSAGE_TYPE_LLM_REPLY,
    MESSAGE_TYPE_LLM_ERROR,
    MESSAGE_TYPE_LLM_LOADING,
    MESSAGE_TYPE_LLM_STREAM_TOKEN
)


def create_llm_reply_message(text: str) -> dict:
    """Create LLM reply message"""
    return {
        "type": MESSAGE_TYPE_LLM_REPLY,
        "text": text
    }


def create_llm_error_message(error: str) -> dict:
    """Create LLM error message"""
    return {
        "type": MESSAGE_TYPE_LLM_ERROR,
        "message": error
    }


def create_llm_loading_message() -> dict:
    """Create LLM loading message"""
    return {
        "type": MESSAGE_TYPE_LLM_LOADING,
        "status": "generating"
    }


def create_llm_stream_token_message(token: str, accumulated: str) -> dict:
    """Create LLM stream token message"""
    return {
        "type": MESSAGE_TYPE_LLM_STREAM_TOKEN,
        "token": token,
        "accumulated": accumulated
    }


