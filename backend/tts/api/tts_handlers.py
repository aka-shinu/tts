import asyncio
import json
from typing import Optional
from fastapi import WebSocket
from ..service.styletts_service import StyleTTSService
from ..service.audio_processor import chunk_audio, audio_to_base64
from .message_types import (
    create_audio_chunk_message,
    create_audio_error_message,
    create_audio_loading_message
)


async def send_tts_audio(
    websocket: WebSocket,
    tts_service: StyleTTSService,
    text: str
):
    """
    Synthesize and send TTS audio for text.
    
    Args:
        websocket: WebSocket connection
        tts_service: StyleTTS service instance
        text: Text to synthesize
    """
    try:
        if not tts_service.is_ready():
            print("TTS service not ready, initializing now...")
            try:
                tts_service.initialize()
                if not tts_service.is_ready():
                    print("TTS service failed to initialize, skipping audio synthesis")
                    return
            except Exception as init_error:
                print(f"Error initializing TTS service: {init_error}")
                import traceback
                traceback.print_exc()
                return
        
        try:
            loading_message = create_audio_loading_message()
            await websocket.send_text(json.dumps(loading_message))
        except Exception as send_error:
            print(f"Error sending loading message: {send_error}")
            return
        
        print(f"Synthesizing audio for: {text[:50]}...")
        try:
            audio_bytes = await asyncio.to_thread(tts_service.synthesize, text)
            
            if audio_bytes is None:
                error_message = create_audio_error_message("Audio synthesis failed")
                await websocket.send_text(json.dumps(error_message))
                return
            
            import numpy as np
            import soundfile as sf
            from io import BytesIO
            from ..config.audio_constants import AUDIO_SAMPLE_RATE
            
            audio_array, _ = sf.read(BytesIO(audio_bytes))
            audio_chunks = chunk_audio(audio_array, chunk_duration_ms=1000)
            
            print(f"Generated {len(audio_chunks)} audio chunks")
            
            for i, chunk in enumerate(audio_chunks):
                audio_base64 = audio_to_base64(chunk)
                chunk_message = create_audio_chunk_message(audio_base64, i)
                
                try:
                    await websocket.send_text(json.dumps(chunk_message))
                    if (i + 1) % 5 == 0:
                        print(f"Sent {i + 1}/{len(audio_chunks)} audio chunks")
                except Exception as send_error:
                    print(f"Error sending audio chunk: {send_error}")
                    break
            
            print(f"Audio synthesis complete, sent {len(audio_chunks)} chunks")
            
        except Exception as synth_error:
            print(f"Error during audio synthesis: {synth_error}")
            import traceback
            traceback.print_exc()
            error_message = create_audio_error_message(str(synth_error))
            try:
                await websocket.send_text(json.dumps(error_message))
            except:
                print("Could not send error message - connection may be closed")
    except Exception as e:
        print(f"Error in send_tts_audio: {e}")
        import traceback
        traceback.print_exc()
        try:
            error_message = create_audio_error_message(str(e))
            await websocket.send_text(json.dumps(error_message))
        except:
            print("Could not send error message - connection may be closed")











