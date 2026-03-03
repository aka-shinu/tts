import numpy as np
from dataclasses import dataclass
from typing import Tuple, Optional
from io import BytesIO
import soundfile as sf


@dataclass
class AudioCleanerConfig:
    """Single source of truth for all thresholds."""
    sample_rate: int = 24000
    
    # Energy thresholds (RMS-based)
    silence_floor: float = 0.015          # Below this = silence
    speech_floor: float = 0.04            # Above this = definite speech
    artifact_ceiling: float = 0.08        # Artifacts usually below this
    
    # Timing (milliseconds)
    fade_in_ms: int = 8
    fade_out_ms: int = 20
    analysis_window_ms: int = 10
    
    # Trim limits (safety bounds)
    max_trim_start_ms: int = 200
    max_trim_end_ms: int = 500
    min_audio_ms: int = 100
    
    # Artifact detection
    high_freq_threshold_hz: int = 6000
    zcr_artifact_threshold: int = 2000    # Zero-crossing rate for noise
    
    def ms_to_samples(self, ms: int) -> int:
        return int(ms * self.sample_rate / 1000)


class AudioCleaner:
    """
    Efficient audio cleaner for TTS output.
    Fixes: start clicks/pops, end glitches/artifacts.
    """
    
    def __init__(self, config: Optional[AudioCleanerConfig] = None):
        self.config = config or AudioCleanerConfig()
    
    def clean(self, audio: np.ndarray) -> np.ndarray:
        """Main entry: clean start and end in single pass."""
        if len(audio) < self.config.ms_to_samples(self.config.min_audio_ms):
            return audio
        
        # Preprocessing
        audio = self._to_mono(audio)
        audio = audio - np.mean(audio)  # Remove DC offset
        
        # Find speech boundaries using energy envelope
        start_idx, end_idx = self._find_speech_boundaries(audio)
        
        # Trim
        audio = audio[start_idx:end_idx]
        
        if len(audio) < self.config.ms_to_samples(50):
            return audio
        
        # Remove end artifacts (the "hzz" sound)
        audio = self._remove_end_artifact(audio)
        
        # Apply fades
        audio = self._apply_fades(audio)
        
        return audio
    
    def _to_mono(self, audio: np.ndarray) -> np.ndarray:
        if audio.ndim > 1:
            return np.mean(audio, axis=1)
        return audio
    
    def _find_speech_boundaries(self, audio: np.ndarray) -> Tuple[int, int]:
        """
        Find where actual speech starts and ends using energy envelope.
        Returns (start_index, end_index).
        """
        window = self.config.ms_to_samples(self.config.analysis_window_ms)
        hop = window // 2
        
        # Compute RMS energy envelope
        n_frames = (len(audio) - window) // hop + 1
        if n_frames < 3:
            return 0, len(audio)
        
        energy = np.zeros(n_frames)
        for i in range(n_frames):
            frame = audio[i * hop : i * hop + window]
            energy[i] = np.sqrt(np.mean(frame ** 2))
        
        # Find start: first frame above speech threshold
        max_start_frame = self.config.ms_to_samples(self.config.max_trim_start_ms) // hop
        start_frame = 0
        for i in range(min(max_start_frame, n_frames)):
            if energy[i] > self.config.speech_floor:
                # Go back one frame for safety
                start_frame = max(0, i - 1)
                break
        
        # Find end: last frame above silence threshold (scan backwards)
        max_end_frames = self.config.ms_to_samples(self.config.max_trim_end_ms) // hop
        end_frame = n_frames
        for i in range(n_frames - 1, max(0, n_frames - max_end_frames), -1):
            if energy[i] > self.config.silence_floor:
                # Include this frame + one more for safety
                end_frame = min(n_frames, i + 2)
                break
        
        start_idx = start_frame * hop
        end_idx = min(len(audio), end_frame * hop + window)
        
        return start_idx, end_idx
    
    def _remove_end_artifact(self, audio: np.ndarray) -> np.ndarray:
        """
        Detect and remove end artifacts using combined metrics:
        - Low energy + High zero-crossing rate = noise artifact
        - Sudden energy drop followed by low-level noise = glitch
        """
        window = self.config.ms_to_samples(self.config.analysis_window_ms)
        scan_limit = self.config.ms_to_samples(self.config.max_trim_end_ms)
        scan_limit = min(scan_limit, len(audio) // 2)  # Never scan more than half
        
        if len(audio) < window * 3:
            return audio
        
        # Scan backwards looking for artifact signature
        artifact_start = None
        consecutive_artifact = 0
        required_consecutive = 2
        
        for pos in range(len(audio) - window, len(audio) - scan_limit, -window // 2):
            frame = audio[pos : pos + window]
            
            # Compute metrics
            rms = np.sqrt(np.mean(frame ** 2))
            peak = np.max(np.abs(frame))
            zcr = np.sum(np.abs(np.diff(np.signbit(frame)))) / len(frame) * self.config.sample_rate
            
            # Artifact signature: low energy + high zero-crossing (noise-like)
            is_artifact = (
                rms < self.config.artifact_ceiling and
                zcr > self.config.zcr_artifact_threshold and
                peak < self.config.artifact_ceiling * 2
            )
            
            if is_artifact:
                consecutive_artifact += 1
                artifact_start = pos
            else:
                if consecutive_artifact >= required_consecutive:
                    # Found speech after artifact region - cut here
                    cut_point = pos + window
                    
                    # Safety: don't cut more than max_trim_end_ms
                    removed = len(audio) - cut_point
                    if removed < self.config.ms_to_samples(self.config.max_trim_end_ms):
                        return audio[:cut_point]
                
                consecutive_artifact = 0
                artifact_start = None
        
        # Handle artifact extending to the end
        if consecutive_artifact >= required_consecutive and artifact_start is not None:
            removed = len(audio) - artifact_start
            if removed < self.config.ms_to_samples(self.config.max_trim_end_ms):
                return audio[:artifact_start]
        
        return audio
    
    def _apply_fades(self, audio: np.ndarray) -> np.ndarray:
        """Apply smooth fade-in and fade-out."""
        fade_in = self.config.ms_to_samples(self.config.fade_in_ms)
        fade_out = self.config.ms_to_samples(self.config.fade_out_ms)
        
        if len(audio) < fade_in + fade_out + 100:
            return audio
        
        # Fade in (raised cosine for smoothness)
        if fade_in > 0:
            fade_in_curve = (1 - np.cos(np.linspace(0, np.pi, fade_in))) / 2
            audio[:fade_in] *= fade_in_curve
        
        # Fade out
        if fade_out > 0:
            fade_out_curve = (1 + np.cos(np.linspace(0, np.pi, fade_out))) / 2
            audio[-fade_out:] *= fade_out_curve
        
        return audio


class AudioCleanerAdvanced(AudioCleaner):
    """
    Extended cleaner with FFT-based artifact detection.
    Use when basic cleaner isn't enough.
    """
    
    def _remove_end_artifact(self, audio: np.ndarray) -> np.ndarray:
        """Enhanced detection using frequency analysis."""
        # First pass: basic detection
        audio = super()._remove_end_artifact(audio)
        
        # Second pass: frequency-based detection for stubborn artifacts
        window = self.config.ms_to_samples(30)  # Larger window for FFT
        scan_limit = self.config.ms_to_samples(300)
        
        if len(audio) < window * 2:
            return audio
        
        scan_limit = min(scan_limit, len(audio) // 3)
        
        for pos in range(len(audio) - window, len(audio) - scan_limit, -window // 2):
            frame = audio[pos : pos + window]
            
            if self._is_high_freq_artifact(frame):
                # Found artifact - find where clean audio ends
                cut_point = self._find_clean_boundary(audio, pos)
                if cut_point is not None:
                    return audio[:cut_point]
        
        return audio
    
    def _is_high_freq_artifact(self, frame: np.ndarray) -> bool:
        """Check if frame contains high-frequency artifact."""
        # Apply window and FFT
        windowed = frame * np.hanning(len(frame))
        spectrum = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(len(frame), 1 / self.config.sample_rate)
        
        # Split into bands
        low_mask = freqs < 2000
        high_mask = freqs > self.config.high_freq_threshold_hz
        
        if not np.any(low_mask) or not np.any(high_mask):
            return False
        
        low_energy = np.sum(spectrum[low_mask] ** 2)
        high_energy = np.sum(spectrum[high_mask] ** 2)
        
        # Artifact signature: high frequencies dominate in quiet frame
        rms = np.sqrt(np.mean(frame ** 2))
        
        return (
            rms < self.config.artifact_ceiling and
            high_energy > low_energy * 0.5  # Unusual ratio for speech
        )
    
    def _find_clean_boundary(self, audio: np.ndarray, artifact_pos: int) -> Optional[int]:
        """Find where clean speech ends before artifact."""
        window = self.config.ms_to_samples(10)
        
        for pos in range(artifact_pos, max(0, artifact_pos - self.config.ms_to_samples(200)), -window):
            frame = audio[pos : pos + window]
            rms = np.sqrt(np.mean(frame ** 2))
            
            if rms > self.config.speech_floor:
                # Found speech - cut after this
                return pos + window
        
        return artifact_pos