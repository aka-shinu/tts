import asyncio
from typing import Optional
from ..service.llm_service import LLMService
from .message_types import (
    create_llm_reply_message,
    create_llm_error_message,
    create_llm_loading_message,
    create_llm_stream_token_message
)


async def handle_llm_generation(
    llm_service: LLMService,
    message: str,
    conversation_history: Optional[list] = None
) -> dict:
    """Handle LLM text generation asynchronously"""
    from ..config.model_constants import GENERATION_TIMEOUT
    
    try:
        print(f"Starting generation in thread...")
        result = await asyncio.wait_for(
            asyncio.to_thread(
                llm_service.generate_reply,
                message,
                conversation_history
            ),
            timeout=GENERATION_TIMEOUT
        )
        print(f"Generation completed, result length: {len(result.get('text', ''))}")
        return create_llm_reply_message(result["text"])
    except asyncio.TimeoutError:
        error_msg = f"Generation timed out after {GENERATION_TIMEOUT} seconds"
        print(error_msg)
        return create_llm_error_message(error_msg)
    except Exception as e:
        error_msg = f"Generation error: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        return create_llm_error_message(error_msg)


async def send_llm_reply(
    websocket,
    llm_service: LLMService,
    transcription_text: str,
    conversation_history: Optional[list] = None
):
    """Generate and send LLM reply for transcription"""
    import json
    
    try:
        if not llm_service.is_ready():
            print("LLM service not ready, initializing now...")
            try:
                llm_service.initialize()
                if not llm_service.is_ready():
                    print("LLM service failed to initialize, skipping reply generation")
                    return
            except Exception as init_error:
                print(f"Error initializing LLM service: {init_error}")
                import traceback
                traceback.print_exc()
                return
        
        try:
            loading_message = create_llm_loading_message()
            await websocket.send_text(json.dumps(loading_message))
        except Exception as send_error:
            print(f"Error sending loading message: {send_error}")
            return
        
        print(f"Generating reply for: {transcription_text[:50]}...")
        try:
            reply_message = await handle_llm_generation(
                llm_service,
                transcription_text,
                conversation_history
            )
            
            print(f"Reply generated: {reply_message.get('text', '')[:50]}...")
            print(f"Reply message type: {reply_message.get('type')}")
            print(f"Reply message text length: {len(reply_message.get('text', ''))}")
            try:
                reply_json = json.dumps(reply_message)
                print(f"Sending reply message (length: {len(reply_json)} bytes)...")
                await websocket.send_text(reply_json)
                print("Reply message sent successfully")
            except Exception as send_error:
                print(f"Error sending reply message: {send_error}")
                import traceback
                traceback.print_exc()
        except Exception as gen_error:
            print(f"Error during generation: {gen_error}")
            import traceback
            traceback.print_exc()
            error_message = create_llm_error_message(str(gen_error))
            try:
                await websocket.send_text(json.dumps(error_message))
            except:
                print("Could not send error message - connection may be closed")
    except Exception as e:
        print(f"Error in send_llm_reply: {e}")
        import traceback
        traceback.print_exc()
        try:
            error_message = create_llm_error_message(str(e))
            await websocket.send_text(json.dumps(error_message))
        except:
            print("Could not send error message - connection may be closed")


async def send_llm_reply_stream(
    websocket,
    llm_service: LLMService,
    transcription_text: str,
    conversation_history: Optional[list] = None,
    tts_service=None,
):
    import json
    import threading
    from .streaming.stream_processor import StreamProcessor
    from .message_types import create_llm_error_message

    cancelled = threading.Event()

    try:
        processor = StreamProcessor(websocket, llm_service, tts_service, cancelled)
        await processor.process_stream(transcription_text, conversation_history)
    except asyncio.CancelledError:
        cancelled.set()
        cancel_message = create_llm_error_message("Generation cancelled by new request")
        try:
            await websocket.send_text(json.dumps(cancel_message))
        except Exception:
            pass
        raise
    except Exception as e:
        error_message = create_llm_error_message(str(e))
        try:
            await websocket.send_text(json.dumps(error_message))
        except Exception:
            pass

