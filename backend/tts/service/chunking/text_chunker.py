import re
from typing import List
from ...config.model_constants import TTS_MAX_TEXT_LENGTH
from ...config.chunking_constants import TTS_TARGET_CHUNK_SIZE, TTS_MAX_SENTENCE_LENGTH


def calculate_adaptive_chunk_size(total_text_length: int, chunk_index: int = 0) -> int:
    """
    Calculate adaptive chunk size based on total text length and chunk index.
    Uses progressive strategy: small first chunk for TTFB, then optimizes for throughput.
    
    Args:
        total_text_length: Total length of text to be chunked
        chunk_index: Index of current chunk (0 = first chunk)
        
    Returns:
        Adaptive target chunk size
    """
    # Progressive strategy: optimize TTFB for first chunk, then maximize throughput
    if chunk_index == 0:
        # First chunk: prioritize TTFB (30-50 chars)
        return min(50, max(30, total_text_length))
    elif chunk_index == 1:
        # Second chunk: build buffer (100 chars)
        return min(100, total_text_length)
    else:
        # Chunk 3+: Adaptive based on total text length for maximum throughput
        if total_text_length < 2000:
            return 250
        elif total_text_length < 5000:
            return 350
        else:
            return min(450, TTS_MAX_TEXT_LENGTH)


def split_text_into_chunks(text: str) -> List[str]:
    """
    Split long text into chunks for TTS synthesis using sentence-priority chunking.
    Uses progressive adaptive chunking: small first chunk for TTFB, then optimizes for throughput.
    Prioritizes sentence boundaries, then punctuation, then falls back to hard splits.
    Never splits mid-sentence unless sentence > TTS_MAX_SENTENCE_LENGTH.
    
    Args:
        text: Input text to split
        
    Returns:
        List of text chunks
    """
    total_length = len(text)
    
    if total_length <= TTS_MAX_TEXT_LENGTH:
        return [text]
    
    sentences = re.split(r'([.!?]+(?:\s+|$))', text)
    
    chunks = []
    current_chunk = ""
    chunk_index = 0
    
    for i in range(0, len(sentences), 2):
        if i + 1 < len(sentences):
            sentence = sentences[i] + sentences[i + 1]
        else:
            sentence = sentences[i]
        
        sentence = sentence.strip()
        if not sentence:
            continue
        
        # Calculate adaptive chunk size for current chunk index
        adaptive_chunk_size = calculate_adaptive_chunk_size(total_length, chunk_index)
        
        if len(sentence) > TTS_MAX_SENTENCE_LENGTH:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""
                chunk_index += 1
            
            # For long sentences, use current chunk size
            sub_chunks = _split_long_sentence(sentence, adaptive_chunk_size)
            chunks.extend(sub_chunks[:-1])
            chunk_index += len(sub_chunks) - 1
            current_chunk = sub_chunks[-1] if sub_chunks else ""
        elif len(current_chunk) + len(sentence) + 1 > adaptive_chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = sentence
            chunk_index += 1
        else:
            if current_chunk:
                current_chunk += " " + sentence
            else:
                current_chunk = sentence
    
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    final_chunks = []
    chunk_index = 0
    for chunk in chunks:
        if len(chunk) > TTS_MAX_TEXT_LENGTH:
            # Use adaptive chunk size for splitting
            adaptive_chunk_size = calculate_adaptive_chunk_size(total_length, chunk_index)
            sub_chunks = _split_by_punctuation(chunk, adaptive_chunk_size)
            final_chunks.extend(sub_chunks)
            chunk_index += len(sub_chunks)
        else:
            final_chunks.append(chunk)
            chunk_index += 1
    
    return final_chunks


def _split_long_sentence(sentence: str, chunk_size: int = None) -> List[str]:
    """Split a very long sentence using punctuation as secondary boundaries."""
    if chunk_size is None:
        chunk_size = TTS_TARGET_CHUNK_SIZE
    
    parts = re.split(r'([,;:]\s+)', sentence)
    chunks = []
    current = ""
    
    for i in range(0, len(parts), 2):
        if i + 1 < len(parts):
            part = parts[i] + parts[i + 1]
        else:
            part = parts[i]
        
        if len(current) + len(part) > TTS_MAX_TEXT_LENGTH and current:
            chunks.append(current.strip())
            current = part
        else:
            current += part
    
    if current.strip():
        chunks.append(current.strip())
    
    return chunks


def _split_by_punctuation(text: str, chunk_size: int = None) -> List[str]:
    """Split text by punctuation marks when exceeding max length."""
    if chunk_size is None:
        chunk_size = TTS_TARGET_CHUNK_SIZE
    
    parts = re.split(r'([,;:]\s+)', text)
    chunks = []
    current = ""
    
    for i in range(0, len(parts), 2):
        if i + 1 < len(parts):
            part = parts[i] + parts[i + 1]
        else:
            part = parts[i]
        
        if len(current) + len(part) > TTS_MAX_TEXT_LENGTH and current:
            chunks.append(current.strip())
            current = part
        else:
            current += part
    
    if current.strip():
        chunks.append(current.strip())
    
    if not chunks:
        for i in range(0, len(text), TTS_MAX_TEXT_LENGTH):
            chunks.append(text[i:i + TTS_MAX_TEXT_LENGTH])
    
    return chunks

