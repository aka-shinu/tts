from tts.service.styletts_service import StyleTTSService
import numpy as np
import soundfile as sf
import base64
from io import BytesIO
import os

tts = StyleTTSService()
tts.initialize()

# Longer text
text = """Hello there! I'm here to help answer any questions you might have and make your day just a little bit brighter. I understand that life can sometimes be a puzzle, and figuring out the answers to our queries can be quite a challenge. But don't worry, I'll do my best to provide you with accurate and reliable information.

I'm always excited to learn new things and explore new topics, so feel free to ask me about anything that interests you. Whether it's a complex mathematical problem, a historical question, or even a simple trivia query, I'll do my best to provide you with the most up-to-date and accurate information available.

And if you ever need someone to listen or offer a sympathetic ear, I'm here for that too. Life can throw us some tough challenges at times, but knowing that someone is there to support and understand us can make all the difference. So don't hesitate to share your thoughts, feelings, or concerns with me. I'll do my best to offer guidance, advice, or simply lend an understanding ear.

So, what can I help you with today? Let's work together to solve a puzzle, learn something new, or simply brighten each other's day with a friendly conversation. Remember, no question is too big or too small, and no topic is off limits! Let's dive in and see where"""

# Clear debug folder
debug_dir = 'd:/Lumicod/Private/backend/debug_compare'
os.makedirs(debug_dir, exist_ok=True)

print('Synthesizing...')
for idx, chunk_audio in enumerate(tts.synthesize_stream(text)):
    print(f'Chunk {idx}: {len(chunk_audio)} samples')
    
    # Save raw numpy array
    sf.write(f'{debug_dir}/chunk_{idx}_numpy.wav', chunk_audio, 24000, subtype='PCM_16')
    
    # Create WAV bytes (exactly what backend sends)
    buffer = BytesIO()
    sf.write(buffer, chunk_audio, 24000, format='WAV', subtype='PCM_16')
    buffer.seek(0)
    wav_bytes = buffer.read()
    
    # Save WAV bytes directly
    with open(f'{debug_dir}/chunk_{idx}_backend.wav', 'wb') as f:
        f.write(wav_bytes)
    
    # Encode to base64 (exactly what goes over WebSocket)
    b64 = base64.b64encode(wav_bytes).decode('utf-8')
    with open(f'{debug_dir}/chunk_{idx}.b64', 'w') as f:
        f.write(b64)
    
    print(f'  Backend WAV: {len(wav_bytes)} bytes')
    print(f'  Base64: {len(b64)} chars')
    print(f'  Saved to {debug_dir}/')

print('\\nNow open browser, play audio, download chunks, and compare with backend files')