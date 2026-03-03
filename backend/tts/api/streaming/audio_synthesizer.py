import asyncio
import json
import numpy as np
import soundfile as sf
from io import BytesIO
from typing import Optional
from fastapi import WebSocket
import threading
from ...service.styletts_service import StyleTTSService
from ...service.audio_processor import ensure_mono, audio_to_wav_bytes
import base64
from ...api.message_types import (
    create_audio_chunk_message,
    create_audio_error_message,
    create_audio_loading_message,
)
from llm.config.sentence_constants import (
    PAUSE_PERIOD_MS,
    PAUSE_EXCLAMATION_MS,
    PAUSE_QUESTION_MS,
    PAUSE_COMMA_MS,
    PAUSE_ELLIPSIS_MS,
)


class AudioSynthesizer:
    """
    Handles audio synthesis for streaming TTS.
    
    Streams audio chunks as they are synthesized for low latency.
    Audio quality enhancements are applied per-chunk in StyleTTSService.
    """
    
    def __init__(
        self,
        websocket: WebSocket,
        tts_service: StyleTTSService,
        cancelled: threading.Event = None,
    ):
        self.websocket = websocket
        self.tts_service = tts_service
        self.cancelled = cancelled or threading.Event()
        self.sample_rate = 24000  # Match TTS sample rate
        self.chunk_index = 0

    def _add_sentence_pause(self, audio: np.ndarray, punctuation: str) -> np.ndarray:
        """Add appropriate pause after sentence based on punctuation."""
        pause_ms = {
            ".": PAUSE_PERIOD_MS,
            "!": PAUSE_EXCLAMATION_MS,
            "?": PAUSE_QUESTION_MS,
            ",": PAUSE_COMMA_MS,
            "...": PAUSE_ELLIPSIS_MS,
        }.get(punctuation, PAUSE_PERIOD_MS)
        
        pause_samples = int(pause_ms * self.sample_rate / 1000)
        pause = np.zeros(pause_samples, dtype=audio.dtype)
        
        return np.concatenate([audio, pause])

    async def synthesize(self, text: str, punctuation: str = ".") -> None:
        """
        Synthesize text and stream audio chunks via WebSocket.
        
        Streams each chunk as it's synthesized for low latency.
        """
        if not text.strip() or self.cancelled.is_set():
            return

        if not self.tts_service.is_ready():
            await self._init_tts()
            if not self.tts_service.is_ready():
                return

        try:
            await self._send_loading_message()
            
            # Stream chunks as they are synthesized
            chunk_generator = await asyncio.to_thread(
                lambda: list(self.tts_service.synthesize_stream(text))
            )
            
            for chunk_audio in chunk_generator:
                if self.cancelled.is_set():
                    break
                    
                if chunk_audio is None or len(chunk_audio) == 0:
                    continue
                
                # Add pause to last chunk only
                # (intermediate chunks already have natural spacing)
                audio_array = ensure_mono(chunk_audio)
                
                # Send chunk immediately
                await self._send_audio_chunk(audio_array)

        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[TTS] Error: {e}")
            import traceback
            traceback.print_exc()
            await self._send_error(str(e))

    async def _init_tts(self) -> None:
        """Initialize TTS service if not ready."""
        try:
            self.tts_service.initialize()
        except Exception as e:
            print(f"[TTS] Init error: {e}")

    async def _send_loading_message(self) -> None:
        if self.cancelled.is_set():
            return
        message = create_audio_loading_message("synthesizing")
        await self.websocket.send_text(json.dumps(message))

    async def _send_audio_chunk(self, audio_array: np.ndarray) -> None:
        """Send a single audio chunk as base64."""
        if len(audio_array) == 0:
            return
        
        audio_array = ensure_mono(audio_array)
        wav_bytes = audio_to_wav_bytes(audio_array)
        
        # DEBUG: Save what we're about to send
        import os
        debug_dir = os.path.join(os.path.dirname(__file__), "..", "..", "debug_websocket")
        os.makedirs(debug_dir, exist_ok=True)
        with open(os.path.join(debug_dir, f"chunk_{self.chunk_index}_backend.wav"), "wb") as f:
            f.write(wav_bytes)
        print(f"[DEBUG] Saved backend chunk {self.chunk_index}: {len(wav_bytes)} bytes")
        
        chunk_base64 = base64.b64encode(wav_bytes).decode("utf-8")
        
        # DEBUG: Save the base64 string too
        with open(os.path.join(debug_dir, f"chunk_{self.chunk_index}_base64.txt"), "w") as f:
            f.write(chunk_base64)
        print(f"[DEBUG] Base64 length: {len(chunk_base64)}")
        
        chunk_message = create_audio_chunk_message(chunk_base64, self.chunk_index)
        self.chunk_index += 1

        try:
            await self.websocket.send_text(json.dumps(chunk_message))
        except Exception as e:
            print(f"Error sending audio chunk: {e}")

    async def _send_error(self, error_message: str) -> None:
        if self.cancelled.is_set():
            return
        message = create_audio_error_message(error_message)
        try:
            await self.websocket.send_text(json.dumps(message))
        except Exception:
            pass

