import numpy as np
from typing import List
from scipy import signal
from ...config.chunking_constants import (
    CHUNK_FADE_OUT_MS,
    CHUNK_FADE_IN_MS,
    CHUNK_OVERLAP_MS,
    CHUNK_OVERLAP_SAMPLES,
)
from ...config.quality_constants import AUDIO_SAMPLE_RATE


def apply_fade_to_chunk(audio: np.ndarray, fade_out_ms: float = None, fade_in_ms: float = None) -> np.ndarray:
    """
    Apply fade-in and/or fade-out to an audio chunk using cosine curves.
    
    Args:
        audio: Audio array
        fade_out_ms: Fade-out duration in milliseconds
        fade_in_ms: Fade-in duration in milliseconds
        
    Returns:
        Audio with fades applied
    """
    result = audio.copy()
    
    if fade_out_ms is not None:
        fade_out_samples = int(fade_out_ms * AUDIO_SAMPLE_RATE / 1000)
        if len(result) > fade_out_samples:
            # Use cosine fade for smoother transition
            t = np.linspace(0, np.pi, fade_out_samples)
            fade_out = (1 + np.cos(t)) / 2  # Starts at 1, ends at 0
            result[-fade_out_samples:] *= fade_out
    
    if fade_in_ms is not None:
        fade_in_samples = int(fade_in_ms * AUDIO_SAMPLE_RATE / 1000)
        if len(result) > fade_in_samples:
            # Use cosine fade for smoother transition
            t = np.linspace(0, np.pi, fade_in_samples)
            fade_in = (1 - np.cos(t)) / 2  # Starts at 0, ends at 1
            result[:fade_in_samples] *= fade_in
    
    return result


def match_boundary_energy(tail: np.ndarray, head: np.ndarray, sample_rate: int = AUDIO_SAMPLE_RATE) -> np.ndarray:
    """
    Match energy levels at chunk boundaries to prevent audible seams.
    
    Args:
        tail: End of previous chunk
        head: Start of current chunk
        
    Returns:
        Head chunk with energy adjusted
    """
    if len(tail) < 50 or len(head) < 50:
        return head
    
    # Get energy of tail region
    tail_energy = np.sqrt(np.mean(tail[-50:]**2))
    
    # Get energy of head region
    head_energy = np.sqrt(np.mean(head[:50]**2))
    
    if head_energy < 1e-10:
        return head
    
    # Calculate ratio and limit adjustment
    ratio = tail_energy / head_energy
    ratio = np.clip(ratio, 0.7, 1.4)  # Limit adjustment range
    
    # Gradual adjustment over first 100ms
    adjustment_samples = min(int(0.1 * sample_rate), len(head) // 2)
    if adjustment_samples > 0:
        head = head.copy()
        adjustment = np.linspace(ratio, 1.0, adjustment_samples)
        head[:adjustment_samples] *= adjustment
    
    return head


def concatenate_with_overlap(audio_chunks: List[np.ndarray]) -> np.ndarray:
    """
    Concatenate audio chunks with overlap and crossfading to prevent boundary artifacts.
    Uses phase-aware crossfading with energy matching.
    
    Args:
        audio_chunks: List of audio arrays to concatenate
        
    Returns:
        Concatenated audio array with smooth crossfaded transitions
    """
    if not audio_chunks:
        return np.array([], dtype=np.float32)
    
    if len(audio_chunks) == 1:
        return audio_chunks[0].copy()

    # Processing is now done in styletts_service._process_audio()
    # Just do crossfading here
    chunks = [chunk.copy() for chunk in audio_chunks if len(chunk) > 0]
    if not chunks:
        return np.array([], dtype=np.float32)

    overlap_samples = CHUNK_OVERLAP_SAMPLES
    cleaned_chunks = chunks
    result_parts = []
    
    for i, chunk in enumerate(cleaned_chunks):
        if len(chunk) == 0:
            continue
        
        chunk_rms = np.sqrt(np.mean(chunk**2))
        if chunk_rms < 0.001:
            continue
        
        if i == 0:
            if len(chunk) > overlap_samples * 2:
                result_parts.append(chunk[:-overlap_samples])
                overlap_end = chunk[-overlap_samples:].copy()
            else:
                result_parts.append(chunk)
                overlap_end = None
        else:
            # Apply energy matching before crossfading
            if overlap_end is not None:
                chunk = match_boundary_energy(overlap_end, chunk, AUDIO_SAMPLE_RATE)
            
            if overlap_end is not None and len(chunk) >= overlap_samples:
                overlap_start = chunk[:overlap_samples].copy()
                
                crossfade_length = min(len(overlap_end), len(overlap_start), overlap_samples)
                
                # Use cosine crossfade for smooth transition
                t = np.linspace(0, np.pi, crossfade_length)
                crossfade = (1 - np.cos(t)) / 2  # 0 to 1
                
                overlap_end_aligned = overlap_end[:crossfade_length]
                overlap_start_aligned = overlap_start[:crossfade_length]
                
                # Equal-power crossfade (prevents energy dip)
                crossfaded = (
                    overlap_end_aligned * np.sqrt(1 - crossfade) +
                    overlap_start_aligned * np.sqrt(crossfade)
                )
                
                result_parts.append(crossfaded)
                
                if len(chunk) > overlap_samples * 2:
                    result_parts.append(chunk[overlap_samples:-overlap_samples])
                    overlap_end = chunk[-overlap_samples:].copy()
                elif len(chunk) > overlap_samples:
                    result_parts.append(chunk[overlap_samples:])
                    overlap_end = None
                else:
                    overlap_end = None
            else:
                if overlap_end is not None:
                    result_parts.append(overlap_end)
                result_parts.append(chunk)
                overlap_end = None
    
    if overlap_end is not None:
        result_parts.append(overlap_end)
    
    if not result_parts:
        return np.array([], dtype=np.float32)
    
    concatenated = np.concatenate(result_parts)
    
    if len(concatenated) == 0:
        return np.array([], dtype=np.float32)
    
    return concatenated.astype(np.float32)


def clean_boundary_regions(audio: np.ndarray, boundary_positions: List[int]) -> np.ndarray:
    """Apply aggressive cleaning to boundary regions to remove radio artifacts."""
    from ..audio.boundary_cleaner import clean_boundary_regions as _clean_boundary_regions
    return _clean_boundary_regions(audio, boundary_positions)


def concatenate_audio_chunks(
    audio_chunks: List[np.ndarray],
    clean_boundaries: bool = True
) -> np.ndarray:
    """
    Concatenate audio chunks with proper fading and boundary cleaning.
    
    Args:
        audio_chunks: List of audio arrays to concatenate
        clean_boundaries: Whether to apply boundary-specific cleaning
        
    Returns:
        Concatenated audio array
    """
    if not audio_chunks:
        return np.array([], dtype=np.float32)
    
    if len(audio_chunks) == 1:
        return audio_chunks[0]
    
    concatenated = concatenate_with_overlap(audio_chunks)
    
    if clean_boundaries and len(audio_chunks) > 1:
        boundary_positions = []
        current_pos = 0
        for i, chunk in enumerate(audio_chunks[:-1]):
            current_pos += len(chunk)
            boundary_positions.append(current_pos)
        
        concatenated = clean_boundary_regions(concatenated, boundary_positions)
    
    return concatenated

