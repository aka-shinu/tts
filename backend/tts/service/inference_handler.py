from typing import Optional, Dict, Any, Generator
import numpy as np
import torch
import hashlib
import time
from ..config.model_constants import TTS_MAX_TEXT_LENGTH
from ..config.inference_constants import (
    TTS_TEMPERATURE,
    TTS_LENGTH_RATIO,
    TTS_EMBEDDING_SCALE,
    TTS_DIFFUSION_STEPS,
    TTS_ALPHA,
    TTS_BETA,
    LENGTH_RATIO_SHORT,
    LENGTH_RATIO_MEDIUM,
    LENGTH_RATIO_LONG,
    TEXT_LENGTH_SHORT,
    TEXT_LENGTH_MEDIUM,
)
from ..config.quality_constants import AUDIO_SAMPLE_RATE
from .inference.phonemizer_wrapper import phonemize_text, configure_espeak
from .inference.diffusion_handler import create_sampler, run_diffusion
from .inference.text_processor import process_text_for_synthesis
from .inference.style_applier import StyleApplier
from .inference.audio_generator import generate_audio_from_features
from .chunking.text_chunker import split_text_into_chunks
from .chunking.audio_concatenator import concatenate_audio_chunks
from .prosody.prosody_analyzer import analyze_text_prosody, extract_emotion_from_text
from .prosody.energy_calculator import calculate_energy_parameters


class InferenceHandler:
    """Handle text-to-audio inference with configured parameters"""
    
    def __init__(self, models_dict: Dict[str, Any]):
        self.models_dict = models_dict
        self.tts_model = models_dict["tts_model"]
        self.ASR_models = models_dict["ASR_models"]
        self.F0_models = models_dict["F0_models"]
        self.plbert = models_dict["plbert"]
        self.config = models_dict["config"]
        self.device = models_dict["device"]
        self.phonemizer = models_dict["phonemizer"]
        self.text_cleaner = models_dict.get("text_cleaner")
        
        torch.manual_seed(42)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(42)
        import random
        import numpy as np
        random.seed(42)
        np.random.seed(42)
        
        self.style_applier = StyleApplier(models_dict, self.device)
        print("Precomputing reference style...")
        self.style_applier.precompute_reference_style()
    
    def synthesize(
        self,
        text: str,
        temperature: float = TTS_TEMPERATURE,
        length_ratio: float = None
    ) -> np.ndarray:
        """
        Synthesize audio from text.
        Uses seed based on reference audio path for voice consistency across all sentences.
        
        Args:
            text: Input text to synthesize
            temperature: Temperature for style diffusion
            length_ratio: Length ratio for duration prediction (None for adaptive)
            
        Returns:
            Audio array as numpy array
        """
        if not text.strip():
            return np.array([], dtype=np.float32)
        
        energy_params = calculate_energy_parameters(text)

        # Use fixed length_ratio for consistent speed (0.85 = fast)
        length_ratio = TTS_LENGTH_RATIO

        if len(text) > TTS_MAX_TEXT_LENGTH:
            return self._synthesize_long_text(text, temperature, length_ratio, energy_params)
        
        # Single chunk synthesis (short/medium length) - track performance metrics
        synthesis_start_time = time.time()
        audio, retry_count = self._generate_audio(text, temperature, length_ratio, None, energy_params)
        synthesis_time = time.time() - synthesis_start_time
        
        if len(audio) > 0:
            # NOTE: All audio quality enhancement (start/end fixes, normalization)
            # is now handled by styletts_service._process_audio() to avoid duplicate processing
            
            text_length = len(text)
            audio_duration = len(audio) / 24000.0
            
            # Calculate RTF and other metrics
            chunk_rtf = synthesis_time / audio_duration if audio_duration > 0 else 0
            chars_per_sec = text_length / synthesis_time if synthesis_time > 0 else 0
            speed_ratio = audio_duration / synthesis_time if synthesis_time > 0 else 0
            ttfb_ms = synthesis_time * 1000
            
            print(f"Single chunk synthesis: {text_length} chars, {synthesis_time:.2f}s (audio: {audio_duration:.2f}s, RTF: {chunk_rtf:.2f}, {speed_ratio:.2f}x, {chars_per_sec:.1f} chars/sec, TTFB: {ttfb_ms:.0f}ms, retries: {retry_count})")
            
            # RTF warnings
            from ..config.quality_constants import RTF_WARNING_THRESHOLD, RTF_CRITICAL_THRESHOLD, MIN_CHARS_PER_SEC
            if chunk_rtf > RTF_CRITICAL_THRESHOLD:
                print(f"  ⚠⚠ RTF > 1.0: Slower than real-time")
            elif chunk_rtf > RTF_WARNING_THRESHOLD:
                print(f"  ⚠ RTF > 0.8: Approaching real-time limit")
            
            if chars_per_sec < MIN_CHARS_PER_SEC:
                print(f"  ⚠ Throughput below real-time minimum ({MIN_CHARS_PER_SEC} chars/sec)")
        
        return audio
    
    def synthesize_chunks(
        self,
        text: str,
        temperature: float = TTS_TEMPERATURE,
        length_ratio: float = None
    ) -> Generator[np.ndarray, None, None]:
        """
        Stream audio chunks from text - yields each chunk individually.
        No concatenation - chunks are yielded one by one for streaming.
        
        Args:
            text: Input text to synthesize
            temperature: Temperature for style diffusion
            length_ratio: Length ratio for duration prediction
            
        Yields:
            Audio arrays, one per sentence/chunk
        """
        if not text.strip():
            return
        
        energy_params = calculate_energy_parameters(text)
        length_ratio = TTS_LENGTH_RATIO
        
        # Always split into chunks, even for short text (for consistent behavior)
        final_chunks = split_text_into_chunks(text)
        print(f"Streaming {len(final_chunks)} chunks for TTS (no concatenation)")
        
        ref_path = self.style_applier._cached_ref_audio_path or "default"
        path_hash = hashlib.md5(str(ref_path).encode()).hexdigest()
        base_seed = int(path_hash[:8], 16) % (2**31)
        
        for i, chunk in enumerate(final_chunks):
            if not chunk.strip():
                continue
            
            chunk_energy_params = calculate_energy_parameters(chunk.strip())
            chunk_length_ratio = chunk_energy_params["speed_ratio"]
            
            print(f"  Chunk {i+1}/{len(final_chunks)}: {chunk[:50]}...")
            
            chunk_audio, retry_count = self._generate_audio_with_seed(
                chunk.strip(),
                temperature,
                chunk_length_ratio,
                base_seed,
                0,
                chunk_energy_params
            )
            
            if len(chunk_audio) > 0:
                from ..config.quality_constants import MIN_AUDIO_RMS, MIN_AUDIO_PEAK
                rms = np.sqrt(np.mean(chunk_audio**2))
                max_val = np.max(np.abs(chunk_audio))
                
                if rms >= MIN_AUDIO_RMS and max_val >= MIN_AUDIO_PEAK:
                    audio_duration = len(chunk_audio) / 24000.0
                    print(f"    Chunk {i+1} ready: {len(chunk.strip())} chars, {audio_duration:.2f}s audio")
                    yield chunk_audio
                else:
                    print(f"    Warning: Chunk {i+1} quality too low, skipping")
    
    def _calculate_adaptive_length_ratio(self, text: str) -> float:
        """
        Calculate adaptive length_ratio based on text length for consistent speed.
        
        Args:
            text: Input text
            
        Returns:
            Adaptive length_ratio value
        """
        text_len = len(text)
        if text_len < TEXT_LENGTH_SHORT:
            return LENGTH_RATIO_SHORT
        elif text_len < TEXT_LENGTH_MEDIUM:
            return LENGTH_RATIO_MEDIUM
        else:
            return LENGTH_RATIO_LONG
    
    
    def _synthesize_long_text(
        self,
        text: str,
        temperature: float,
        length_ratio: float,
        energy_params: Dict[str, float] = None
    ) -> np.ndarray:
        """
        Synthesize long text by splitting into chunks.
        Uses consistent seed across all chunks for voice consistency.
        Uses adaptive length_ratio for each chunk based on its length.
        """
        """
        Synthesize long text by splitting into chunks.
        Uses consistent seed across all chunks for voice consistency.
        
        Args:
            text: Long text to synthesize
            temperature: Temperature for style diffusion
            length_ratio: Length ratio for duration prediction
            
        Returns:
            Concatenated audio array
        """
        ref_path = self.style_applier._cached_ref_audio_path or "default"
        path_hash = hashlib.md5(str(ref_path).encode()).hexdigest()
        base_seed = int(path_hash[:8], 16) % (2**31)
        
        total_text_length = len(text)
        final_chunks = split_text_into_chunks(text)
        print(f"Splitting long text ({total_text_length} chars) into {len(final_chunks)} chunks for TTS")
        
        audio_parts = []
        total_synthesis_time = 0.0
        retry_counts = []
        synthesis_start_time = time.time()
        first_chunk_complete_time = None
        
        for i, chunk in enumerate(final_chunks):
            if chunk.strip():
                chunk_energy_params = calculate_energy_parameters(chunk.strip())
                chunk_length_ratio = chunk_energy_params["speed_ratio"]
                chunk_start_time = time.time()
                print(f"  Synthesizing chunk {i+1}/{len(final_chunks)}: {chunk[:50]}... (length_ratio={chunk_length_ratio:.2f})")
                
                chunk_audio, retry_count = self._generate_audio_with_seed(
                    chunk.strip(),
                    temperature,
                    chunk_length_ratio,
                    base_seed,
                    0,
                    chunk_energy_params
                )
                
                chunk_time = time.time() - chunk_start_time
                total_synthesis_time += chunk_time
                retry_counts.append(retry_count)
                
                if len(chunk_audio) > 0:
                    from ..config.quality_constants import MIN_AUDIO_RMS, MIN_AUDIO_PEAK
                    
                    # Audio processing is now handled by styletts_service._process_audio()
                    # which applies simple raised cosine fades
                    
                    rms = np.sqrt(np.mean(chunk_audio**2))
                    max_val = np.max(np.abs(chunk_audio))
                    
                    if rms >= MIN_AUDIO_RMS and max_val >= MIN_AUDIO_PEAK:
                        audio_duration = len(chunk_audio) / 24000.0
                        chunk_text_length = len(chunk.strip())
                        chunk_chars_per_sec = chunk_text_length / chunk_time if chunk_time > 0 else 0
                        chunk_speed_ratio = audio_duration / chunk_time if chunk_time > 0 else 0
                        
                        # Calculate RTF (Real-Time Factor): processing_time / audio_duration
                        chunk_rtf = chunk_time / audio_duration if audio_duration > 0 else 0
                        
                        # Track TTFB (Time to First Byte) - time to first chunk completion
                        if first_chunk_complete_time is None:
                            first_chunk_complete_time = time.time()
                            ttfb_ms = (first_chunk_complete_time - synthesis_start_time) * 1000
                        
                        # Display metrics: RTF as primary, speed_ratio as secondary
                        print(f"    Chunk {i+1} ({chunk_text_length} chars) completed in {chunk_time:.2f}s (audio: {audio_duration:.2f}s, RTF: {chunk_rtf:.2f}, {chunk_speed_ratio:.2f}x, {chunk_chars_per_sec:.1f} chars/sec, retries: {retry_count})")
                        
                        # RTF warnings
                        from ..config.quality_constants import RTF_WARNING_THRESHOLD, RTF_CRITICAL_THRESHOLD
                        if chunk_rtf > RTF_CRITICAL_THRESHOLD:
                            print(f"    ⚠⚠ Chunk RTF > 1.0: Slower than real-time")
                        elif chunk_rtf > RTF_WARNING_THRESHOLD:
                            print(f"    ⚠ Chunk RTF > 0.8: Approaching real-time limit")
                        
                        audio_parts.append(chunk_audio)
                    else:
                        print(f"    Warning: Chunk {i+1} quality too low (RMS: {rms:.6f}, Peak: {max_val:.6f}), skipping")
        
        if audio_parts:
            total_audio_duration = sum(len(chunk) for chunk in audio_parts) / 24000.0
            avg_retries = sum(retry_counts) / len(retry_counts) if retry_counts else 0
            
            # Calculate speed metrics based on total text size
            chars_per_second = total_text_length / total_synthesis_time if total_synthesis_time > 0 else 0
            audio_speed_ratio = total_audio_duration / total_synthesis_time if total_synthesis_time > 0 else 0
            
            # Calculate total RTF (Real-Time Factor)
            total_rtf = total_synthesis_time / total_audio_duration if total_audio_duration > 0 else 0
            
            # Calculate TTFB
            ttfb_ms = (first_chunk_complete_time - synthesis_start_time) * 1000 if first_chunk_complete_time else None
            
            print(f"Long text synthesis complete: {total_text_length} chars, {len(audio_parts)} chunks, {total_synthesis_time:.2f}s total, {total_audio_duration:.2f}s audio")
            
            # Display metrics: RTF as primary, speed_ratio as secondary
            ttfb_str = f", TTFB: {ttfb_ms:.0f}ms" if ttfb_ms is not None else ""
            print(f"  RTF: {total_rtf:.2f}, {audio_speed_ratio:.2f}x realtime, {chars_per_second:.1f} chars/sec{ttfb_str}, avg retries: {avg_retries:.1f}")
            
            # RTF warnings
            from ..config.quality_constants import RTF_WARNING_THRESHOLD, RTF_CRITICAL_THRESHOLD, MIN_CHARS_PER_SEC
            if total_rtf > RTF_CRITICAL_THRESHOLD:
                print(f"  ⚠⚠ Total RTF > 1.0: Slower than real-time")
            elif total_rtf > RTF_WARNING_THRESHOLD:
                print(f"  ⚠ Total RTF > 0.8: Approaching real-time limit")
            
            # Throughput warning
            if chars_per_second < MIN_CHARS_PER_SEC:
                print(f"  ⚠ Throughput below real-time minimum ({MIN_CHARS_PER_SEC} chars/sec)")
            
            # Concatenate chunks with crossfading
            concatenated_audio = concatenate_audio_chunks(audio_parts, clean_boundaries=True)
            
            # NOTE: All audio quality enhancement (start/end fixes, normalization)
            # is now handled by styletts_service._process_audio() to avoid duplicate processing
            # The concatenator already handles boundary smoothing
            
            return concatenated_audio
        else:
            return np.array([], dtype=np.float32)
    
    def _generate_audio(
        self,
        text: str,
        temperature: float,
        length_ratio: float,
        seed: int = None,
        energy_params: Dict[str, float] = None
    ) -> tuple[np.ndarray, int]:
        """
        Internal method to generate audio from text using StyleTTS 2.
        
        Args:
            text: Input text to synthesize
            temperature: Temperature for style diffusion
            length_ratio: Length ratio for duration prediction
            seed: Optional seed for random number generation. 
                  If None, uses conversation seed or generates from reference audio path.
            
        Returns:
            Audio array as numpy array
        """
        if seed is None:
            import hashlib
            ref_path = self.style_applier._cached_ref_audio_path or "default"
            path_hash = hashlib.md5(str(ref_path).encode()).hexdigest()
            seed = int(path_hash[:8], 16) % (2**31)
        
        if energy_params is None:
            energy_params = calculate_energy_parameters(text)
        
        return self._generate_audio_with_seed(text, temperature, length_ratio, seed, 0, energy_params)
    
    def _generate_audio_with_seed(
        self,
        text: str,
        temperature: float,
        length_ratio: float,
        seed: int,
        retry_count: int = 0,
        energy_params: Dict[str, float] = None
    ) -> tuple[np.ndarray, int]:
        """
        Internal method to generate audio from text using StyleTTS 2 with a specific seed.
        
        Args:
            text: Input text to synthesize
            temperature: Temperature for style diffusion
            length_ratio: Length ratio for duration prediction
            seed: Seed for random number generation (ensures consistency)
            retry_count: Number of retries if quality is poor
            
        Returns:
            Audio array as numpy array
        """
        text = text.replace(".", "!")
        from ..config.quality_constants import MIN_AUDIO_RMS, MIN_AUDIO_PEAK, QUALITY_RETRY_MAX
        
        with torch.no_grad():
            import random
            import warnings
            warnings.filterwarnings('ignore', category=UserWarning)
            
            current_seed = seed + retry_count
            torch.manual_seed(current_seed)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(current_seed)
            random.seed(current_seed)
            np.random.seed(current_seed)
            
            tokens, input_lengths, text_mask = process_text_for_synthesis(
                text, self.phonemizer, self.text_cleaner, self.device
            )
            if tokens is None:
                return np.array([], dtype=np.float32), retry_count
            
            if energy_params is None:
                energy_params = calculate_energy_parameters(text)
            
            emotion_data = extract_emotion_from_text(text)
            
            t_en = self.tts_model.text_encoder(tokens, input_lengths, text_mask)
            bert_dur = self.tts_model.bert(tokens, attention_mask=(~text_mask).int())
            d_en = self.tts_model.bert_encoder(bert_dur).transpose(-1, -2)
            
            ref_s = self.style_applier.get_reference_style()
            ref_s = self.style_applier.prepare_style_for_diffusion(ref_s)
            
            noise = torch.randn((1, 256)).unsqueeze(1).to(self.device)
            sampler = create_sampler(self.tts_model)
            
            embedding_scale = energy_params["embedding_scale"]
            
            s_pred = run_diffusion(
                noise,
                bert_dur[0].unsqueeze(0),
                sampler,
                TTS_DIFFUSION_STEPS,
                embedding_scale,
                features=ref_s
            )
            
            beta = energy_params["beta"]
            ref, s = self.style_applier.blend_styles(
                s_pred, ref_s, TTS_ALPHA, beta, emotion_data
            )
            
            audio = generate_audio_from_features(
                self.tts_model,
                tokens,
                input_lengths,
                text_mask,
                t_en,
                bert_dur,
                d_en,
                ref,
                s,
                length_ratio,
                self.device,
                current_seed,
                emotion_data
            )
            
            if len(audio) > 0:
                rms = np.sqrt(np.mean(audio**2))
                max_val = np.max(np.abs(audio))
                
                if rms < MIN_AUDIO_RMS or max_val < MIN_AUDIO_PEAK:
                    if retry_count < QUALITY_RETRY_MAX:
                        return self._generate_audio_with_seed(
                            text, temperature, length_ratio, seed, retry_count + 1, energy_params
                        )
                    else:
                        print(f"Error: Max retries reached for text: {text[:50]}...")
                        return np.array([], dtype=np.float32), retry_count
            
            return audio, retry_count

