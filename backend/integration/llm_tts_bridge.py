import asyncio
from typing import Iterator, Optional
from fastapi import WebSocket
from llm.service.llm_service import LLMService
from tts.service.styletts_service import StyleTTSService
from tts.api.tts_handlers import send_tts_audio

" not used"
async def bridge_llm_to_tts(
    websocket: WebSocket,
    llm_service: LLMService,
    tts_service: StyleTTSService,
    message: str,
    conversation_history: Optional[list] = None,
    tts_enabled: bool = True
):
    """
    Bridge LLM text generation to TTS audio synthesis.
    
    This function:
    1. Streams LLM tokens
    2. Accumulates text chunks
    3. Synthesizes audio for accumulated chunks
    4. Sends audio chunks via WebSocket
    
    Args:
        websocket: WebSocket connection
        llm_service: LLM service instance
        tts_service: TTS service instance
        message: Input message for LLM
        conversation_history: Optional conversation history
        tts_enabled: Whether to enable TTS synthesis
    """
    if not tts_enabled:
        return
    
    try:
        if not llm_service.is_ready():
            return
        
        accumulated_text = ""
        text_buffer = []
        buffer_threshold = 20
        
        stream = llm_service.generate_reply_stream(message, conversation_history)
        
        for token in stream:
            accumulated_text += token
            text_buffer.append(token)
            
            if len(text_buffer) >= buffer_threshold:
                chunk_text = "".join(text_buffer)
                text_buffer = []
                
                asyncio.create_task(
                    send_tts_audio(websocket, tts_service, chunk_text)
                )
        
        if text_buffer:
            chunk_text = "".join(text_buffer)
            asyncio.create_task(
                send_tts_audio(websocket, tts_service, chunk_text)
            )
    except Exception as e:
        print(f"Error in LLM-TTS bridge: {e}")
        import traceback
        traceback.print_exc()











