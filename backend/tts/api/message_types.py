from ..config.model_constants import (
    MESSAGE_TYPE_AUDIO_CHUNK,
    MESSAGE_TYPE_AUDIO_ERROR,
    MESSAGE_TYPE_AUDIO_LOADING
)


def create_audio_chunk_message(audio_data: str, chunk_index: int = 0, text: str = "") -> dict:
    """Create audio chunk message"""
    return {
        "type": MESSAGE_TYPE_AUDIO_CHUNK,
        "audio": audio_data,
        "chunk_index": chunk_index,
        "text": text
    }


def create_audio_error_message(error: str) -> dict:
    """Create audio error message"""
    return {
        "type": MESSAGE_TYPE_AUDIO_ERROR,
        "message": error
    }


def create_audio_loading_message(status: str = "synthesizing") -> dict:
    """Create audio loading message"""
    return {
        "type": MESSAGE_TYPE_AUDIO_LOADING,
        "status": status
    }



