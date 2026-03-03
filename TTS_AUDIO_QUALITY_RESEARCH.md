# TTS Audio Quality Research & Solutions

## Executive Summary

After analyzing the current TTS implementation and researching best practices from production TTS systems (Coqui TTS, NaturalSpeech, StyleTTS2, VITS, Bark), I've identified the root causes and optimal solutions for the 3 major issues:

1. **Compressed Audio Start** - First ~20-50ms sounds clipped/rushed
2. **Radio-like Audio End** - "Hung call" effect at the end
3. **Poor Overall Audio Quality** - Muffled, artificial, low fidelity

## ✅ Implementation Status

All fixes have been implemented in the following new modules:

| Module | Path | Purpose |
|--------|------|---------|
| `start_enhancer.py` | `backend/tts/service/audio/` | Fixes compressed audio starts |
| `end_enhancer.py` | `backend/tts/service/audio/` | Fixes radio-like endings |
| `enhanced_quality.py` | `backend/tts/service/audio/` | Improves overall quality |

### Key Changes Made:

1. **Audio Start Fixes** (`start_enhancer.py`):
   - Lead-in silence padding (25ms)
   - Onset detection before applying fade
   - Natural cosine fade curves (Hann window)
   - Plosive consonant protection

2. **Audio End Fixes** (`end_enhancer.py`):
   - Natural speech ending detection
   - Spectral envelope fade (frequency-aware)
   - Sibilant-preserving filtering (4-8kHz)
   - Artifact tail removal with safety limits

3. **Quality Improvements** (`enhanced_quality.py`):
   - LUFS-based loudness normalization (broadcast standard)
   - Subtle spectral balance enhancement
   - Intelligent click removal (conservative)
   - Minimal processing philosophy

4. **Chunk Concatenation** (`audio_concatenator.py`):
   - Energy matching at boundaries
   - Equal-power crossfade (prevents energy dip)
   - Cosine fade curves

5. **Main Pipeline** (`styletts_service.py`):
   - Updated `_process_audio()` to use new enhancement modules
   - Removed cascaded filters that degraded quality

### New Dependency:
```
pyloudnorm>=0.1.0  # Added to requirements.txt
```

---

## Issue 1: Compressed Audio Start (Attack Transient Problem)

### Root Cause Analysis

The current implementation has several problems causing compressed/clipped audio starts:

1. **Insufficient Pre-padding**: The neural decoder needs "warm-up" samples to generate clean onsets
2. **Aggressive High-Pass Filtering**: 80Hz cutoff removes natural bass frequencies that give warmth to speech onsets
3. **Poor Onset Detection**: The fade-in is applied blindly (20ms) without detecting where actual speech starts
4. **Missing Silence Padding**: Professional TTS adds 10-30ms of silence BEFORE speech to allow playback systems to stabilize

### Current Implementation Problems

```python
# Current: Blind 20ms fade-in regardless of audio content
fade_in_samples = int(AUDIO_SAMPLE_RATE * 0.02)  # 20ms
if fade_in_samples > 0 and len(audio_array) > fade_in_samples:
    fade_in = np.linspace(0, 1, fade_in_samples)
    audio_array[:fade_in_samples] *= fade_in
```

**Problems:**
- Linear fade is harsh and unnatural
- 20ms is too short for plosives (p, b, t, d, k, g)
- No detection of actual speech onset - fade might cut into consonants
- No lead-in silence buffer

### Optimal Solutions (Industry Best Practices)

#### 1. Lead-in Silence Padding (Pre-roll Buffer)
```python
# Add 20-30ms of silence BEFORE the audio
# This allows DACs/playback systems to stabilize and prevents click artifacts
lead_in_ms = 25  # 25ms lead-in
lead_in_samples = int(sample_rate * lead_in_ms / 1000)
silence = np.zeros(lead_in_samples, dtype=np.float32)
audio = np.concatenate([silence, audio])
```

#### 2. Onset Detection-Based Fade
```python
def detect_speech_onset(audio, sample_rate, threshold_db=-40):
    """Find where actual speech starts using energy detection."""
    window_ms = 5  # 5ms analysis windows
    window_samples = int(sample_rate * window_ms / 1000)
    threshold_amp = 10 ** (threshold_db / 20)
    
    for i in range(0, len(audio) - window_samples, window_samples // 2):
        window = audio[i:i + window_samples]
        rms = np.sqrt(np.mean(window ** 2))
        if rms > threshold_amp:
            return max(0, i - window_samples)  # Back up one window
    return 0
```

#### 3. Natural Fade Curves (Cosine/Hann instead of Linear)
```python
def apply_natural_fade_in(audio, fade_ms, sample_rate):
    """Apply perceptually smooth fade-in using raised cosine."""
    onset_idx = detect_speech_onset(audio, sample_rate)
    fade_samples = int(fade_ms * sample_rate / 1000)
    
    # Ensure fade ends before speech onset
    fade_end = min(onset_idx + fade_samples, len(audio))
    fade_length = fade_end
    
    if fade_length > 0:
        # Raised cosine (Hann window) - smoother than linear
        t = np.linspace(0, np.pi, fade_length)
        fade_curve = (1 - np.cos(t)) / 2  # Starts at 0, ends at 1
        audio[:fade_length] *= fade_curve
    
    return audio
```

#### 4. Plosive Protection
```python
# Detect plosive consonants (p, b, t, d, k, g) at start
# These have quick attack transients that need protection
def protect_plosives(audio, sample_rate):
    """Detect and protect plosive attacks at audio start."""
    check_ms = 50  # First 50ms
    check_samples = int(sample_rate * check_ms / 1000)
    
    if len(audio) < check_samples:
        return audio
    
    region = audio[:check_samples]
    
    # Plosives have high zero-crossing rate followed by voiced sound
    zcr = np.sum(np.diff(np.signbit(region)) != 0) / len(region) * sample_rate
    
    if zcr > 1500:  # High ZCR suggests plosive
        # Apply gentler, later fade to preserve attack
        fade_start = int(sample_rate * 0.005)  # Start fade after 5ms
        fade_length = int(sample_rate * 0.015)  # 15ms fade
        
        if fade_start + fade_length <= len(audio):
            fade = np.linspace(0, 1, fade_start)
            audio[:fade_start] *= fade
    
    return audio
```

---

## Issue 2: Radio-like Audio End (Tail Artifacts)

### Root Cause Analysis

The "radio hung call" effect is caused by multiple issues:

1. **Context Drift**: StyleTTS2 loses coherence on long sequences, producing chaotic high-frequency noise
2. **Over-aggressive Filtering**: Current 2.5-3kHz lowpass cuts off natural sibilants ("s", "sh")
3. **Abrupt Cutoffs**: Cutting artifact regions creates discontinuities
4. **Missing Tail Energy Matching**: Chunk boundaries have energy mismatches
5. **Poor Crossfade Implementation**: Current overlap-add creates phase cancellation

### Current Implementation Problems

```python
# Current: Aggressive lowpass that removes natural speech frequencies
lowpass_cutoff_hz = 2500.0  # Too aggressive - removes sibilants!

# Current: Binary artifact detection
if zcr > zcr_threshold and rms > rms_threshold:
    # Just cut the region - creates discontinuity
```

### Optimal Solutions (Industry Best Practices)

#### 1. Spectral Envelope Matching (Key Innovation)
```python
def spectral_envelope_fade(audio, sample_rate, fade_ms=100):
    """
    Apply frequency-aware fade that preserves spectral balance.
    Instead of amplitude fade, gradually reduce high frequencies first.
    """
    from scipy.fft import fft, ifft
    
    fade_samples = int(fade_ms * sample_rate / 1000)
    if fade_samples > len(audio):
        fade_samples = len(audio)
    
    end_region = audio[-fade_samples:].copy()
    
    # Create frequency-domain fade
    fft_data = fft(end_region)
    freqs = np.fft.fftfreq(len(end_region), 1/sample_rate)
    
    # Time-varying lowpass: gradually reduce cutoff over time
    n_windows = 10
    window_size = len(end_region) // n_windows
    
    for i in range(n_windows):
        start_idx = i * window_size
        end_idx = min((i + 1) * window_size, len(end_region))
        
        # Cutoff reduces from 12kHz to 2kHz over the fade
        progress = i / n_windows
        cutoff = 12000 - progress * 10000  # 12kHz -> 2kHz
        
        window = end_region[start_idx:end_idx].copy()
        window_fft = fft(window)
        window_freqs = np.fft.fftfreq(len(window), 1/sample_rate)
        
        # Gentle rolloff above cutoff
        attenuation = 1.0 / (1.0 + (np.abs(window_freqs) / cutoff) ** 2)
        window_fft *= attenuation
        
        end_region[start_idx:end_idx] = np.real(ifft(window_fft))
    
    # Apply amplitude fade on top
    fade_curve = np.exp(-3 * np.linspace(0, 1, fade_samples))  # Exponential decay
    end_region *= fade_curve
    
    audio[-fade_samples:] = end_region
    return audio
```

#### 2. Natural Speech Ending Detection
```python
def detect_natural_ending(audio, sample_rate):
    """
    Detect where speech naturally ends vs. where artifacts begin.
    Uses multiple features: amplitude, spectral centroid, harmonicity.
    """
    window_ms = 20
    window_samples = int(sample_rate * window_ms / 1000)
    hop_samples = window_samples // 2
    
    # Analyze last 500ms
    check_samples = min(int(sample_rate * 0.5), len(audio))
    check_region = audio[-check_samples:]
    
    natural_end = len(audio)
    
    for i in range(len(check_region) - window_samples, 0, -hop_samples):
        window = check_region[i:i + window_samples]
        
        # Calculate features
        rms = np.sqrt(np.mean(window ** 2))
        zcr = np.sum(np.diff(np.signbit(window)) != 0) / len(window) * sample_rate
        
        # Spectral centroid (higher = more noise-like)
        fft_mag = np.abs(np.fft.rfft(window))
        freqs = np.fft.rfftfreq(len(window), 1/sample_rate)
        centroid = np.sum(freqs * fft_mag) / (np.sum(fft_mag) + 1e-10)
        
        # Speech characteristics
        is_speech = (
            rms > 0.05 and          # Has energy
            zcr < 2000 and          # Not too chaotic
            centroid < 4000         # Energy in speech range
        )
        
        # Artifact characteristics
        is_artifact = (
            rms < 0.03 and
            zcr > 2500 and
            centroid > 6000
        )
        
        if is_speech and not is_artifact:
            # Found speech, set natural end a bit after this
            natural_end = len(audio) - check_samples + i + window_samples + hop_samples
            break
    
    return natural_end
```

#### 3. Sibilant-Preserving Filtering
```python
def sibilant_aware_cleanup(audio, sample_rate):
    """
    Clean high-frequency artifacts while preserving sibilants.
    Sibilants (s, sh, z) have structured 4-8kHz content.
    Artifacts are chaotic 8kHz+ noise.
    """
    from scipy import signal
    
    # Multi-band processing
    bands = [
        (0, 4000, 1.0),       # Full speech - keep
        (4000, 8000, 0.85),   # Sibilant range - slight reduction
        (8000, 12000, 0.3),   # Artifact range - significant reduction
        (12000, 24000, 0.1),  # Ultra-high - heavy reduction
    ]
    
    nyquist = sample_rate / 2
    result = np.zeros_like(audio)
    
    for low, high, gain in bands:
        if high > nyquist:
            high = nyquist - 100
        if low >= high:
            continue
            
        # Bandpass filter
        sos = signal.butter(4, [low, high], btype='band', fs=sample_rate, output='sos')
        band = signal.sosfilt(sos, audio)
        result += band * gain
    
    return result
```

#### 4. Smooth Chunk Concatenation with Phase Alignment
```python
def concatenate_with_phase_alignment(chunks, sample_rate, overlap_ms=30):
    """
    Concatenate audio chunks with phase-aware crossfading.
    Prevents phase cancellation artifacts at boundaries.
    """
    from scipy import signal
    
    overlap_samples = int(overlap_ms * sample_rate / 1000)
    
    if len(chunks) == 1:
        return chunks[0]
    
    result = []
    
    for i, chunk in enumerate(chunks):
        if i == 0:
            result.append(chunk[:-overlap_samples])
            prev_tail = chunk[-overlap_samples:]
        else:
            curr_head = chunk[:overlap_samples]
            
            # Find optimal phase alignment using cross-correlation
            correlation = signal.correlate(prev_tail, curr_head, mode='full')
            max_corr_idx = np.argmax(correlation)
            shift = max_corr_idx - len(prev_tail) + 1
            
            # Limit shift to prevent too much adjustment
            shift = np.clip(shift, -overlap_samples//4, overlap_samples//4)
            
            # Create crossfade
            fade_length = overlap_samples - abs(shift)
            if fade_length > 0:
                t = np.linspace(0, np.pi, fade_length)
                fade_out = (1 + np.cos(t)) / 2
                fade_in = (1 - np.cos(t)) / 2
                
                # Align and crossfade
                if shift >= 0:
                    crossfaded = prev_tail[shift:shift+fade_length] * fade_out + \
                                curr_head[:fade_length] * fade_in
                else:
                    crossfaded = prev_tail[:fade_length] * fade_out + \
                                curr_head[-shift:-shift+fade_length] * fade_in
                
                result.append(crossfaded)
            
            # Add remaining chunk
            if i < len(chunks) - 1:
                result.append(chunk[overlap_samples:-overlap_samples])
                prev_tail = chunk[-overlap_samples:]
            else:
                result.append(chunk[overlap_samples:])
    
    return np.concatenate(result)
```

---

## Issue 3: Poor Overall Audio Quality

### Root Cause Analysis

1. **Over-processing**: Too many cascaded filters degrade quality
2. **Improper Normalization**: RMS-only normalization ignores perceptual loudness
3. **Missing High-Frequency Content**: Aggressive lowpass removes brilliance
4. **No Spectral Balance**: Bass/treble ratio is off
5. **Click Detection Too Aggressive**: Removes legitimate transients

### Current Implementation Problems

```python
# Multiple cascaded filters that compound quality loss:
cleaned = remove_buzz_and_glitches(cleaned, sample_rate)  # Filter 1
cleaned = remove_radio_noise(cleaned, sample_rate)         # Filter 2+3+4
cleaned = remove_clicks_and_pops(cleaned)                   # Amplitude mangling
cleaned = smooth_transitions(cleaned)                       # More smoothing
cleaned = apply_soft_limiting(cleaned)                      # Compression
```

### Optimal Solutions (Industry Best Practices)

#### 1. Minimal Processing Philosophy
```python
def minimal_quality_enhancement(audio, sample_rate):
    """
    Apply minimal, targeted processing.
    Less is more for audio quality.
    """
    # Step 1: Remove DC offset (always needed)
    audio = audio - np.mean(audio)
    
    # Step 2: Gentle high-pass to remove rumble (60Hz, not 80Hz)
    sos = signal.butter(2, 60, btype='high', fs=sample_rate, output='sos')
    audio = signal.sosfilt(sos, audio)
    
    # Step 3: Perceptual loudness normalization (LUFS-based)
    audio = normalize_lufs(audio, sample_rate, target_lufs=-18)
    
    # Step 4: Soft limiting only if peaks exceed -1dB
    peak = np.max(np.abs(audio))
    if peak > 0.89:  # -1dB
        audio = np.tanh(audio * 1.2) / np.tanh(1.2)  # Soft saturation
    
    return audio
```

#### 2. LUFS-Based Normalization (Broadcast Standard)
```python
def normalize_lufs(audio, sample_rate, target_lufs=-18):
    """
    Normalize using LUFS (Loudness Units Full Scale).
    This is the broadcast standard for perceptually consistent loudness.
    """
    try:
        import pyloudnorm as pyln
        
        meter = pyln.Meter(sample_rate)
        current_lufs = meter.integrated_loudness(audio)
        
        if np.isinf(current_lufs) or np.isnan(current_lufs):
            # Fallback to RMS
            return audio * 0.3 / (np.sqrt(np.mean(audio**2)) + 1e-10)
        
        gain_db = target_lufs - current_lufs
        gain_linear = 10 ** (gain_db / 20)
        
        return audio * gain_linear
    except ImportError:
        # Fallback to weighted RMS
        return audio * 0.1 / (np.sqrt(np.mean(audio**2)) + 1e-10)
```

#### 3. Spectral Balance Enhancement
```python
def enhance_spectral_balance(audio, sample_rate):
    """
    Enhance spectral balance for clearer, warmer speech.
    Adds subtle presence boost without harshness.
    """
    from scipy.fft import fft, ifft
    
    fft_audio = fft(audio)
    freqs = np.fft.fftfreq(len(audio), 1/sample_rate)
    
    # Presence boost: subtle emphasis around 3-5kHz for clarity
    presence_boost = 1.0 + 0.15 * np.exp(-((np.abs(freqs) - 4000) / 1500) ** 2)
    
    # Warmth: subtle boost below 250Hz
    warmth_boost = 1.0 + 0.1 * np.exp(-((np.abs(freqs)) / 200) ** 2)
    
    # Air: subtle boost above 10kHz for brilliance
    air_boost = 1.0 + 0.08 * (1 / (1 + np.exp(-(np.abs(freqs) - 10000) / 2000)))
    
    # Apply subtle enhancements
    fft_audio *= presence_boost * warmth_boost * air_boost
    
    return np.real(ifft(fft_audio))
```

#### 4. Improved Click/Pop Detection
```python
def intelligent_click_removal(audio, sample_rate):
    """
    Remove only actual clicks/pops, preserve legitimate transients.
    Uses local context to distinguish clicks from speech.
    """
    window_ms = 2
    window_samples = max(1, int(sample_rate * window_ms / 1000))
    
    # Calculate local derivative
    diff = np.abs(np.diff(audio))
    
    # Calculate local statistics for adaptive threshold
    local_mean = np.convolve(diff, np.ones(window_samples)/window_samples, mode='same')
    local_std = np.sqrt(np.convolve((diff - local_mean)**2, 
                                      np.ones(window_samples)/window_samples, mode='same'))
    
    # Adaptive threshold: 4 sigma above local mean (very conservative)
    threshold = local_mean + 4 * local_std
    
    # Find clicks
    click_indices = np.where(diff > threshold)[0]
    
    if len(click_indices) > 0:
        cleaned = audio.copy()
        for idx in click_indices:
            if 2 < idx < len(cleaned) - 2:
                # Interpolate using surrounding samples
                cleaned[idx] = np.mean([cleaned[idx-2], cleaned[idx-1], 
                                        cleaned[idx+1], cleaned[idx+2]])
        return cleaned
    
    return audio
```

---

## Long Text Handling: Best Practices

### Current Issues

1. **Fixed chunk sizes** don't account for natural speech units
2. **Sentence-based splitting** can create awkward pauses
3. **Energy discontinuities** at boundaries
4. **Prosody breaks** don't match natural speech rhythm

### Optimal Chunking Strategy

#### 1. Prosody-Aware Chunking
```python
def prosody_aware_chunking(text, max_chars=300):
    """
    Split text based on prosodic boundaries, not just punctuation.
    Prosodic phrases are natural speech units.
    """
    # Priority 1: Sentence boundaries
    sentence_pattern = r'(?<=[.!?])\s+'
    
    # Priority 2: Clause boundaries (commas, semicolons, colons)
    clause_pattern = r'(?<=[,;:])\s+'
    
    # Priority 3: Phrase boundaries (conjunctions)
    phrase_pattern = r'\s+(?=and|or|but|so|because|although|while|when|if)\s+'
    
    chunks = []
    current_chunk = ""
    
    sentences = re.split(sentence_pattern, text)
    
    for sentence in sentences:
        if len(current_chunk) + len(sentence) < max_chars:
            current_chunk += sentence + " "
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            if len(sentence) > max_chars:
                # Split long sentence at clause boundaries
                clauses = re.split(clause_pattern, sentence)
                for clause in clauses:
                    if len(clause) > max_chars:
                        # Split at phrase boundaries
                        phrases = re.split(phrase_pattern, clause)
                        chunks.extend(phrases)
                    else:
                        chunks.append(clause)
            else:
                current_chunk = sentence + " "
    
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks
```

#### 2. Energy-Matched Concatenation
```python
def energy_matched_concatenation(chunks_audio, sample_rate):
    """
    Match energy levels at chunk boundaries to prevent audible seams.
    """
    tail_ms = 50
    head_ms = 50
    tail_samples = int(tail_ms * sample_rate / 1000)
    head_samples = int(head_ms * sample_rate / 1000)
    
    normalized_chunks = []
    
    for i, chunk in enumerate(chunks_audio):
        if i > 0:
            # Get energy of previous chunk's tail
            prev_tail_energy = np.sqrt(np.mean(normalized_chunks[-1][-tail_samples:]**2))
            
            # Get energy of current chunk's head
            curr_head_energy = np.sqrt(np.mean(chunk[:head_samples]**2))
            
            if curr_head_energy > 0:
                # Match energy at boundary
                ratio = prev_tail_energy / curr_head_energy
                ratio = np.clip(ratio, 0.7, 1.4)  # Limit adjustment
                
                # Gradual adjustment over first 100ms
                adjustment_samples = int(0.1 * sample_rate)
                adjustment = np.linspace(ratio, 1.0, adjustment_samples)
                
                chunk = chunk.copy()
                chunk[:adjustment_samples] *= adjustment
        
        normalized_chunks.append(chunk)
    
    return normalized_chunks
```

#### 3. Inter-Chunk Silence Optimization
```python
def optimize_inter_chunk_silence(chunks_audio, sample_rate):
    """
    Add natural pauses between chunks based on content.
    Sentence boundaries get longer pauses than clause boundaries.
    """
    silence_durations = {
        'sentence': 200,   # 200ms for sentence end
        'clause': 100,     # 100ms for clause end
        'phrase': 50,      # 50ms for phrase end
    }
    
    result = []
    
    for i, chunk in enumerate(chunks_audio):
        result.append(chunk)
        
        if i < len(chunks_audio) - 1:
            # Determine pause type based on chunk ending
            # (In practice, analyze text to determine boundary type)
            pause_ms = silence_durations['clause']
            
            pause_samples = int(pause_ms * sample_rate / 1000)
            result.append(np.zeros(pause_samples, dtype=np.float32))
    
    return np.concatenate(result)
```

---

## Implementation Priority

### High Priority (Immediate Impact)

1. **Add lead-in silence padding** (10-25ms before audio)
2. **Implement onset detection** before applying fade-in
3. **Use cosine fade curves** instead of linear
4. **Implement spectral envelope fade** for endings
5. **Reduce filter order** (4 instead of 8) for gentler processing

### Medium Priority (Quality Improvement)

6. **Add LUFS normalization** (install pyloudnorm)
7. **Implement sibilant-aware filtering** (4-8kHz preservation)
8. **Phase-aligned chunk concatenation**
9. **Energy matching at boundaries**

### Low Priority (Polish)

10. **Spectral balance enhancement**
11. **Prosody-aware chunking**
12. **Adaptive silence insertion**

---

## Specific Code Changes Required

### File: `styletts_service.py` - `_process_audio()`

**Add:**
- Lead-in silence padding (25ms)
- Onset-aware fade-in
- Spectral envelope fade-out

### File: `quality_enhancer.py`

**Modify:**
- `clean_audio_end()` - use spectral envelope fade
- `smooth_transitions()` - use cosine curves
- Add `normalize_lufs()` function

### File: `audio_concatenator.py`

**Modify:**
- `concatenate_with_overlap()` - add phase alignment
- Add energy matching function

### File: `denoiser.py`

**Modify:**
- Reduce filter orders (8 → 4)
- Make click detection more conservative
- Remove cascaded processing

### File: `audio_generator.py`

**Modify:**
- Preserve sibilants in end processing (4-8kHz)
- Use gentler artifact detection thresholds

---

## Dependencies to Add

```
pyloudnorm>=0.1.0  # LUFS normalization
```

---

## Testing Checklist

- [ ] Test with plosive-starting words ("Peter", "Bob", "Take")
- [ ] Test with sibilant-ending words ("stress", "fish", "buzz")
- [ ] Test 5-second samples
- [ ] Test 30-second samples  
- [ ] Test 2-minute samples (chunked)
- [ ] A/B comparison with before/after
- [ ] Measure spectral content (should have energy up to 10kHz+)
