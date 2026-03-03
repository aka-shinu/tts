from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from transcription.whisper_service import WhisperService
from transcription.audio_processor import convert_pcm_to_float, validate_audio_format
from llm.service.llm_service import LLMService
from llm.api.llm_handlers import send_llm_reply_stream
from tts.service.styletts_service import StyleTTSService
from tts.api.style_handlers import router as style_router
from integration.llm_tts_bridge import bridge_llm_to_tts
from config.settings import SERVER_PORT
import json
import time
import numpy as np
import asyncio

whisper_service = WhisperService()
llm_service = LLMService()
tts_service = StyleTTSService()

@asynccontextmanager
async def lifespan(app: FastAPI):
    from llm.config.llm_settings import LLM_LAZY_LOAD
    from tts.config.tts_settings import TTS_LAZY_LOAD
    
    whisper_service.initialize()
    
    if not LLM_LAZY_LOAD:
        print("Initializing LLM service...")
        try:
            llm_service.initialize()
            if llm_service.is_ready():
                print("✓ LLM service initialized and ready")
            else:
                print("⚠ LLM service initialized but not ready")
        except Exception as e:
            print(f"✗ Error initializing LLM service: {e}")
    else:
        print("LLM service will load on first use (lazy loading)")
    
    if not TTS_LAZY_LOAD:
        print("Initializing TTS service...")
        try:
            tts_service.initialize()
            if tts_service.is_ready():
                print("✓ TTS service initialized and ready")
            else:
                print("⚠ TTS service initialized but not ready")
        except Exception as e:
            print(f"✗ Error initializing TTS service: {e}")
    else:
        print("TTS service will load on first use (lazy loading)")
    
    print("All services initialized")
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(style_router)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    audio_buffer = bytearray()
    buffer_size_threshold = 64000
    last_process_time = 0
    process_interval = 3.0
    last_speech_time = 0
    current_generation_task = None  # Track current generation task for cancellation
    
    try:
        while True:
            data = await websocket.receive_bytes()
            
            if not validate_audio_format(data):
                continue
            
            audio_buffer.extend(data)
            
            current_time = time.time()
            
            time_since_speech = current_time - last_speech_time
            
            should_process = (
                len(audio_buffer) >= buffer_size_threshold or 
                (current_time - last_process_time) >= process_interval
            )
            
            if should_process and len(audio_buffer) > 0:
                try:
                    audio_array = convert_pcm_to_float(bytes(audio_buffer))
                    
                    if audio_array is not None and len(audio_array) > 0:
                        result = whisper_service.transcribe(audio_array)
                        
                        has_text = result.get("text", "") and len(result.get("text", "").strip()) >= 3
                        
                        if has_text:
                            last_speech_time = current_time
                            transcription_text = result["text"]
                            
                            response = {
                                "type": "transcription",
                                "text": transcription_text,
                                "language": result.get("language", "unknown")
                            }
                            
                            await websocket.send_text(json.dumps(response))
                            
                            # Cancel previous generation if it's still running
                            if current_generation_task and not current_generation_task.done():
                                print("⚠ Interrupting previous generation - cancelling...")
                                current_generation_task.cancel()
                                try:
                                    await current_generation_task
                                except asyncio.CancelledError:
                                    print("✓ Previous generation cancelled successfully")
                                except Exception as e:
                                    print(f"Error while cancelling previous generation: {e}")
                            
                            # Start new generation task
                            print(f"🚀 Starting new generation for: {transcription_text[:50]}...")
                            current_generation_task = asyncio.create_task(
                                send_llm_reply_stream(websocket, llm_service, transcription_text, None, tts_service)
                            )
                    
                    audio_buffer.clear()
                    last_process_time = current_time
                except Exception as e:
                    print(f"Processing error: {e}")
                    import traceback
                    traceback.print_exc()
                    audio_buffer.clear()
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        error_response = {
            "type": "error",
            "message": str(e)
        }
        try:
            await websocket.send_text(json.dumps(error_response))
        except:
            pass

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=SERVER_PORT)

