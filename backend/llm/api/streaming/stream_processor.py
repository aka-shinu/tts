import asyncio
import json
import threading
import queue
from typing import Optional, Iterator
from fastapi import WebSocket
from ...service.llm_service import LLMService
from ...service.grammar.sentence_detector import SentenceDetector
from ...service.streaming.task_manager import TTSTaskManager
from ...api.message_types import (
    create_llm_stream_token_message,
    create_llm_reply_message,
    create_llm_error_message,
    create_llm_loading_message,
)


class StreamProcessor:
    def __init__(
        self,
        websocket: WebSocket,
        llm_service: LLMService,
        tts_service=None,
        cancelled: threading.Event = None,
    ):
        self.websocket = websocket
        self.llm_service = llm_service
        self.tts_service = tts_service
        self.cancelled = cancelled or threading.Event()
        self.sentence_detector = SentenceDetector()
        self.task_manager = TTSTaskManager()

    async def process_stream(
        self, transcription_text: str, conversation_history: Optional[list] = None
    ) -> None:
        if not self.llm_service.is_ready():
            await self._initialize_llm_service()

        await self._send_loading_message()
    
        stream = self.llm_service.generate_reply_stream(
            transcription_text, conversation_history
        )

        token_queue = queue.Queue()
        stream_exception = [None]

        def consume_stream():
            try:
                for token in stream:
                    if self.cancelled.is_set():
                        break
                    token_queue.put(token)
                if not self.cancelled.is_set():
                    token_queue.put(None)
            except Exception as e:
                if not self.cancelled.is_set():
                    stream_exception[0] = e
                    token_queue.put(None)

        thread = threading.Thread(target=consume_stream, daemon=True)
        thread.start()

        accumulated_text = ""
        token_count = 0

        while True:
            if self.cancelled.is_set():
                break

            try:
                token = token_queue.get(timeout=0.05)
            except queue.Empty:
                if self.cancelled.is_set():
                    break
                if self.websocket.client_state.name != "CONNECTED":
                    break
                continue

            if token is None:
                break

            if stream_exception[0]:
                raise stream_exception[0]

            token_count += 1
            accumulated_text += token

            await self._send_token(token, accumulated_text)

            result = self.sentence_detector.add_token(token)
            if result:
                sentence, punctuation = result
                print(f"[SENTENCE] Detected complete sentence: {sentence[:50]}... (punctuation: {punctuation})")
                await self._synthesize_sentence(sentence, punctuation)

            if self.cancelled.is_set():
                break
            if self.websocket.client_state.name != "CONNECTED":
                break

            await asyncio.sleep(0)

        if not self.cancelled.is_set():
            await self._send_final_message(accumulated_text)
            remaining = self.sentence_detector.get_remaining()
            if remaining:
                await self._synthesize_sentence(remaining, ".")
        else:
            await self.task_manager.cancel_all()

    async def _initialize_llm_service(self) -> None:
        try:
            self.llm_service.initialize()
            if not self.llm_service.is_ready():
                raise RuntimeError("LLM service failed to initialize")
        except Exception as e:
            raise RuntimeError(f"Error initializing LLM service: {e}")

    async def _send_loading_message(self) -> None:
        message = create_llm_loading_message()
        await self.websocket.send_text(json.dumps(message))

    async def _send_token(self, token: str, accumulated_text: str) -> None:
        if self.cancelled.is_set():
            return
        if self.websocket.client_state.name != "CONNECTED":
            return

        stream_message = create_llm_stream_token_message(token, accumulated_text)
        try:
            await self.websocket.send_text(json.dumps(stream_message))
        except asyncio.CancelledError:
            self.cancelled.set()
            raise
        except Exception as e:
            print(f"Error sending stream token: {e}")

    async def _send_final_message(self, accumulated_text: str) -> None:
        final_message = create_llm_reply_message(accumulated_text.strip())
        await self.websocket.send_text(json.dumps(final_message))

    async def _synthesize_sentence(self, sentence: str, punctuation: str = ".") -> None:
        if not self.tts_service:
            return

        if not sentence or not sentence.strip():
            return

        from tts.api.streaming.audio_synthesizer import AudioSynthesizer

        print(f"[TTS] Synthesizing sentence: {sentence[:50]}... (punctuation: {punctuation})")
        synthesizer = AudioSynthesizer(
            self.websocket, self.tts_service, self.cancelled
        )
        task = asyncio.create_task(synthesizer.synthesize(sentence, punctuation))
        self.task_manager.add_task(task)

