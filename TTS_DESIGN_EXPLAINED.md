# TTS System Design - In-Depth Explanation

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Core Components](#core-components)
4. [Text Processing Pipeline](#text-processing-pipeline)
5. [Inference Pipeline](#inference-pipeline)
6. [Audio Processing & Quality Enhancement](#audio-processing--quality-enhancement)
7. [Chunking Strategy](#chunking-strategy)
8. [Style & Emotion Handling](#style--emotion-handling)
9. [Performance Optimizations](#performance-optimizations)
10. [Integration Flow](#integration-flow)

---

## System Overview

Your TTS system is built on **StyleTTS 2**, a state-of-the-art neural text-to-speech model that generates natural, expressive speech. The system converts text from your LLM into high-quality audio that sounds like a human speaker.

### Key Characteristics
- **Model**: StyleTTS 2 (LibriTTS variant)
- **Sample Rate**: 24 kHz
- **Voice Consistency**: Deterministic seed-based generation
- **Real-time Capable**: Optimized for low latency (RTF < 1.0)
- **Quality Focused**: Multiple artifact removal and enhancement stages

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (TypeScript)                     │
│  - WebSocket Client                                          │
│  - Audio Player                                             │
│  - TTS Service (Browser-based fallback)                     │
└──────────────────────┬──────────────────────────────────────┘
                       │ WebSocket
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              Backend API Layer (FastAPI)                    │
│  - WebSocket Handlers                                       │
│  - Message Routing                                          │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│            Integration Layer (LLM-TTS Bridge)              │
│  - Streams LLM tokens                                       │
│  - Accumulates text chunks                                 │
│  - Triggers TTS synthesis                                   │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              TTS Service Layer                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  StyleTTSService (Main Orchestrator)                │  │
│  │  - Model lifecycle management                       │  │
│  │  - Audio post-processing                             │  │
│  └──────────────┬───────────────────────────────────────┘  │
│                 │                                           │
│                 ▼                                           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  InferenceHandler (Core Inference Engine)            │  │
│  │  - Text chunking                                      │  │
│  │  - Synthesis orchestration                           │  │
│  │  - Quality control                                    │  │
│  └──────────────┬───────────────────────────────────────┘  │
│                 │                                           │
│                 ▼                                           │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Inference Modules                                   │  │
│  │  - Text Processor (phonemization)                    │  │
│  │  - Style Applier (voice style)                       │  │
│  │  - Diffusion Handler (style generation)              │  │
│  │  - Audio Generator (waveform synthesis)             │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              StyleTTS 2 Model Components                    │
│  - Text Encoder (BERT-based)                                │
│  - Duration Predictor (LSTM)                                │
│  - F0 Predictor (Fundamental Frequency)                     │
│  - Decoder (Neural Vocoder)                                 │
│  - Diffusion Model (Style Generation)                       │
└─────────────────────────────────────────────────────────────┘
```

### Component Hierarchy

```
StyleTTSService
├── Model Loading & Initialization
│   ├── ASR Models (Automatic Speech Recognition)
│   ├── F0 Models (Fundamental Frequency)
│   ├── PLBERT (Phoneme-Level BERT)
│   └── TTS Model (Main StyleTTS 2)
│
├── InferenceHandler
│   ├── Text Chunking
│   ├── Prosody Analysis
│   ├── Energy Calculation
│   └── Synthesis Orchestration
│
└── Audio Processing Pipeline
    ├── Artifact Removal
    ├── Quality Enhancement
    ├── Normalization
    └── Format Conversion
```

---

## Core Components

### 1. StyleTTSService (`styletts_service.py`)

**Purpose**: Main service orchestrator that manages model lifecycle and coordinates synthesis.

**Key Responsibilities**:
- **Model Initialization**: Loads all StyleTTS 2 components (ASR, F0, PLBERT, TTS)
- **Deterministic Seeding**: Sets seed=42 for reproducible voice consistency
- **Lazy Loading**: Supports on-demand initialization
- **Audio Post-Processing**: Applies quality enhancements after synthesis

**Key Methods**:
```python
initialize()          # Loads all models and components
synthesize(text)      # Main entry point for text-to-speech
_process_audio()      # Post-processing pipeline
```

**Model Loading Strategy**:
1. Detects model structure (LibriTTS vs full structure)
2. Loads ASR models for style analysis
3. Loads F0 models for pitch prediction
4. Loads PLBERT for phoneme conversion
5. Builds and loads TTS model
6. Precomputes reference style embedding

### 2. InferenceHandler (`inference_handler.py`)

**Purpose**: Core inference engine that handles text-to-audio conversion.

**Key Responsibilities**:
- **Text Chunking**: Splits long text intelligently
- **Adaptive Parameters**: Adjusts synthesis parameters based on text length
- **Quality Control**: Retries synthesis if quality is poor
- **Performance Tracking**: Monitors RTF, TTFB, throughput

**Synthesis Flow**:
```
Text Input
    ↓
Check Length (>300 chars?)
    ├─ No → Single chunk synthesis
    └─ Yes → Multi-chunk synthesis
        ↓
For each chunk:
    ├─ Calculate energy parameters
    ├─ Process text (phonemization)
    ├─ Extract emotion
    ├─ Generate style embedding
    ├─ Run diffusion
    ├─ Blend styles
    ├─ Generate audio
    └─ Quality check (retry if needed)
        ↓
Concatenate chunks
    ↓
Post-process audio
    ↓
Return final audio
```

**Adaptive Length Ratio**:
- Short text (<100 chars): `0.87` (slightly faster)
- Medium text (100-300 chars): `0.85` (balanced)
- Long text (>300 chars): `0.82` (slightly slower, more natural)

### 3. StyleTTS 2 Model Components

#### A. Text Encoder
- **Input**: Phonemized text tokens
- **Output**: Text embeddings (semantic representation)
- **Purpose**: Understands text meaning and context

#### B. Duration Predictor
- **Input**: Text embeddings + style
- **Output**: Duration for each phoneme
- **Purpose**: Determines how long each sound should last
- **Architecture**: LSTM + projection layer

#### C. F0 Predictor (Fundamental Frequency)
- **Input**: Aligned text embeddings
- **Output**: Pitch contour (F0 values)
- **Purpose**: Controls intonation (questions rise, statements fall)
- **Emotion Modulation**: Adjusts pitch based on emotion (confidence, warmth, etc.)

#### D. Decoder (Neural Vocoder)
- **Input**: Aligned embeddings + F0 + noise prediction + reference style
- **Output**: Raw audio waveform
- **Purpose**: Generates actual sound waves
- **Architecture**: Neural vocoder with style conditioning

#### E. Diffusion Model (Style Generation)
- **Input**: Random noise + text embedding
- **Output**: Style embedding (256-dim vector)
- **Purpose**: Generates expressive style for speech
- **Steps**: 8 diffusion steps (configurable)
- **Sampler**: ADPM2Sampler with Karras schedule

---

## Text Processing Pipeline

### Step 1: Text Cleaning (`text_processor.py`)

**Purpose**: Prepare text for phonemization.

**Process**:
1. Normalize punctuation
2. Handle special characters
3. Clean whitespace
4. Apply text cleaner (StyleTTS 2's TextCleaner)

### Step 2: Phonemization (`phonemizer_wrapper.py`)

**Purpose**: Convert text to phonemes (sound units).

**Tool**: eSpeak NG backend
- **Language**: English (en-us)
- **Preserve Punctuation**: Yes
- **Stress Marks**: Yes

**Example**:
```
Text: "Hello, how are you?"
Phonemes: /h/ /ɛ/ /l/ /o/ /h/ /aʊ/ /ɑ/ /r/ /j/ /u/
```

**Why Phonemes?**
- Phonemes are language-independent sound units
- More accurate pronunciation than graphemes (letters)
- Handles homographs (read/read) correctly

### Step 3: Tokenization

**Process**:
1. Convert phonemes to token IDs
2. Create input length tensor
3. Create text mask (for attention)
4. Move to device (CPU/GPU)

**Output**: `(tokens, input_lengths, text_mask)`

---

## Inference Pipeline

### Complete Synthesis Flow

```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Text Processing                                      │
│  - Clean text                                               │
│  - Phonemize (eSpeak)                                        │
│  - Tokenize                                                  │
│  - Create masks                                              │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Text Encoding                                        │
│  - Text Encoder: tokens → t_en (text embeddings)           │
│  - BERT Encoder: tokens → bert_dur (duration features)      │
│  - BERT Encoder: bert_dur → d_en (aligned features)        │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Style Generation (Diffusion)                         │
│  - Get reference style (precomputed)                        │
│  - Generate noise (random)                                  │
│  - Run diffusion (8 steps)                                   │
│  - Output: s_pred (predicted style)                        │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 4: Style Blending                                      │
│  - Blend s_pred with ref_s (reference style)                │
│  - Apply emotion modulation                                 │
│  - Output: ref (blended reference), s (blended style)      │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 5: Duration Prediction                                 │
│  - Duration Predictor: d_en + s → duration                 │
│  - Apply length_ratio (adaptive)                            │
│  - Create alignment matrix                                  │
│  - Align text embeddings                                    │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 6: F0 Prediction                                       │
│  - F0 Predictor: aligned embeddings + s → F0_pred          │
│  - Apply emotion-based pitch modulation                     │
│  - Output: F0 contour                                       │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 7: Audio Generation                                     │
│  - Decoder: aligned embeddings + F0 + noise + ref → audio  │
│  - Output: Raw waveform (numpy array)                      │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 8: Post-Processing                                     │
│  - Artifact removal                                         │
│  - Quality enhancement                                      │
│  - Normalization                                            │
│  - Format conversion                                        │
└─────────────────────────────────────────────────────────────┘
```

### Detailed Step Explanations

#### Step 3: Style Generation (Diffusion)

**What is Diffusion?**
Diffusion models generate data by iteratively denoising random noise. In TTS, this creates expressive style embeddings.

**Process**:
1. Start with random noise: `noise = torch.randn((1, 256))`
2. Run diffusion sampler for 8 steps:
   - Each step removes noise and adds style information
   - Guided by text embedding (`bert_dur`)
   - Conditioned on reference style (`ref_s`)
3. Output: `s_pred` (256-dim style vector)

**Parameters**:
- **Steps**: 8 (balance between quality and speed)
- **Embedding Scale**: 1.9 (controls style strength)
- **Schedule**: Karras schedule (sigma_min=0.0001, sigma_max=3.0)

#### Step 4: Style Blending

**Purpose**: Combine predicted style with reference style for voice consistency.

**Blending Formula**:
```python
ref = alpha * s_pred[:128] + (1 - alpha) * ref_s[:128]
s = beta * s_pred[128:] + (1 - beta) * ref_s[128:]
```

**Parameters**:
- **Alpha (0.5)**: Reference style weight (lower = more reference voice)
- **Beta (0.7)**: Predicted style weight (higher = more expressive)

**Emotion-Adaptive Blending**:
- High emotion → Lower alpha (0.35-0.40), Higher beta (0.80-0.85)
- Low emotion → Standard alpha (0.5), Standard beta (0.7)

#### Step 5: Duration Prediction

**Purpose**: Determine how long each phoneme should last.

**Process**:
1. Encode text with style: `d = text_encoder(d_en, s, lengths, mask)`
2. LSTM processing: `x, _ = lstm(d)`
3. Duration projection: `duration = sigmoid(duration_proj(x))`
4. Apply length ratio: `pred_dur = round(duration * length_ratio)`
5. Create alignment matrix: Maps phonemes to time frames

**Length Ratio Impact**:
- Higher ratio (0.87) → Faster speech, shorter duration
- Lower ratio (0.82) → Slower speech, longer duration

#### Step 6: F0 Prediction

**Purpose**: Predict pitch contour (intonation).

**Process**:
1. Align text embeddings to time frames
2. Predict F0: `F0_pred, N_pred = F0Ntrain(aligned_embeddings, style)`
3. Apply emotion-based pitch modulation:
   - Confidence → +8% pitch
   - Warmth → +6% pitch
   - Emphasis → +4% pitch
   - Concern → -5% pitch

**Pitch Scale Formula**:
```python
pitch_scale = 1.0 + (confidence * 0.08) + (warmth * 0.06) + (emphasis * 0.04)
if concern > 0.2:
    pitch_scale *= (1.0 - concern * 0.05)
pitch_scale = clamp(0.9, 1.15)  # Limit range
F0_pred = F0_pred * pitch_scale
```

#### Step 7: Audio Generation

**Purpose**: Generate actual audio waveform.

**Process**:
1. Decoder takes:
   - Aligned text embeddings (`t_en_aligned`)
   - F0 contour (`F0_pred`)
   - Noise prediction (`N_pred`)
   - Reference style (`decoder_ref`)
2. Generates waveform: `audio = decoder(...)`
3. Post-process:
   - Remove NaN/Inf values
   - Clip to [-1.0, 1.0] range
   - Convert to numpy array

---

## Audio Processing & Quality Enhancement

### Post-Processing Pipeline

```
Raw Audio from Decoder
    ↓
┌─────────────────────────────────────┐
│ 1. Artifact Removal                │
│    - Context drift artifacts        │
│    - High-frequency noise ("hzz")   │
│    - Wind noise                     │
│    - DC offset                      │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 2. End Region Cleaning              │
│    - Low-pass filter (2.5-6 kHz)    │
│    - Frequency-domain filtering     │
│    - Sibilant preservation          │
│    - Artifact tail detection        │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 3. Quality Checks                   │
│    - RMS check (0.005 - 0.3)        │
│    - Peak check (≥ 0.02)            │
│    - Retry if quality poor           │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 4. Normalization                    │
│    - RMS normalization (0.1)        │
│    - Peak normalization (0.85)      │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 5. Fade In/Out                      │
│    - Fade in: 20ms                   │
│    - Fade out: 80-150ms              │
└──────────────┬──────────────────────┘
               ▼
┌─────────────────────────────────────┐
│ 6. Format Conversion                │
│    - Ensure mono                     │
│    - Convert to WAV bytes            │
└─────────────────────────────────────┘
```

### Key Quality Enhancements

#### 1. Context Drift Artifact Removal

**Problem**: Long audio generations can have artifacts at the end (chaotic high-frequency noise).

**Detection**:
- Zero-crossing rate (ZCR) > 2500 Hz
- Low amplitude (< 0.06 peak, < 0.025 RMS)
- High artifact frequency power (> 3x sibilant power)

**Removal**:
- Scan backwards from end
- Detect artifact start point
- Remove artifact tail (max 200ms)
- Preserve legitimate sibilants (4-8 kHz)

#### 2. End Region Cleaning

**Purpose**: Remove high-frequency artifacts ("hzz" sound) while preserving speech.

**Process**:
1. Extract end region (15-20% of audio or 200-500ms)
2. Remove DC offset
3. Apply low-pass filter (5.5-6 kHz for normal, 2.5 kHz for aggressive)
4. Frequency-domain filtering:
   - Attenuate 6-8 kHz range
   - Heavily attenuate 8+ kHz range
5. Detect and remove artifact tail
6. Apply smooth fade-out

**Sibilant Preservation**:
- Sibilants ("s", "sh", "z") have important content in 4-8 kHz
- Artifacts are chaotic noise in 8+ kHz
- Filter preserves sibilants while removing artifacts

#### 3. Trailing Silence Removal

**Purpose**: Remove unnecessary silence at the end.

**Method**: Aggressive trimming (35 dB below peak)
- Removes noise bursts quieter than main speech
- Prevents context drift artifacts from being audible

#### 4. Normalization

**RMS Normalization**:
- Target: 0.1 RMS
- Ensures consistent loudness

**Peak Normalization**:
- Target: 0.85 peak
- Prevents clipping while maximizing volume

#### 5. Fade In/Out

**Fade In**: 20ms
- Prevents clicks at start

**Fade Out**: 80-150ms (adaptive)
- Short audio: 80ms
- Long audio: 120-150ms
- Prevents clicks at end

---

## Chunking Strategy

### Why Chunking?

**Problem**: StyleTTS 2 has a maximum text length (~300-500 chars) for reliable synthesis.

**Solution**: Split long text into chunks, synthesize each, then concatenate.

### Chunking Algorithm

#### Progressive Adaptive Chunking

**Strategy**: Optimize for TTFB (Time to First Byte) first, then maximize throughput.

**Chunk Sizes**:
- **Chunk 0 (First)**: 30-50 chars (fast TTFB)
- **Chunk 1 (Second)**: ~100 chars (build buffer)
- **Chunk 2+**: 250-450 chars (maximize throughput)

**Adaptive Sizing**:
```python
if total_length < 2000:
    chunk_size = 250
elif total_length < 5000:
    chunk_size = 350
else:
    chunk_size = min(450, MAX_LENGTH)
```

#### Splitting Strategy

**Priority Order**:
1. **Sentence boundaries** (`.`, `!`, `?`) - Never split mid-sentence
2. **Punctuation** (`,`, `;`, `:`) - Secondary boundaries
3. **Hard split** - Only if sentence > MAX_SENTENCE_LENGTH

**Example**:
```
Text: "Hello! How are you? I'm fine. What about you? Great! Nice to meet you."

Split:
Chunk 1: "Hello! How are you? I'm fine." (30 chars)
Chunk 2: "What about you? Great!" (25 chars)
Chunk 3: "Nice to meet you." (18 chars)
```

### Concatenation

**Process**:
1. Synthesize each chunk separately
2. Apply quality enhancements to each chunk
3. Concatenate with boundary smoothing
4. Apply final quality pass to concatenated audio

**Boundary Smoothing**:
- Crossfade between chunks (15ms)
- Prevents clicks/pops
- Ensures natural transitions

**Final Processing**:
- Aggressive trailing silence removal
- Context drift artifact removal
- Enhanced end cleaning (400ms, 2.5 kHz filter)
- Longer fade-out (120ms)

---

## Style & Emotion Handling

### Reference Style

**Purpose**: Maintains consistent voice across all generations.

**Source**:
1. **Reference Audio File**: Pre-computed style from audio sample
2. **Default Style**: Generated from model if no reference
3. **Zero Tensor**: Fallback if all else fails

**Precomputation**:
- Computed once during initialization
- Cached for all subsequent generations
- Ensures voice consistency

**Style Extraction**:
```python
# From reference audio
mel = compute_mel_spectrogram(audio)
ref_s = style_encoder(mel) + predictor_encoder(mel)
```

### Emotion Detection

**Purpose**: Modulate speech based on emotional content in text.

**Emotion Types**:
- **Confidence**: Strong, assertive statements
- **Warmth**: Friendly, caring tone
- **Empathy**: Understanding, compassionate
- **Emphasis**: Important points
- **Concern**: Worried, cautious tone
- **Enthusiasm**: Excited, energetic

**Detection Method**:
- Keyword analysis
- Punctuation analysis (`!` → enthusiasm)
- Sentence type detection (questions, exclamations)

**Application**:
1. **Pitch Modulation**: Adjusts F0 based on emotion
2. **Style Blending**: Adapts alpha/beta for emotional expression
3. **Energy Parameters**: Modifies speed and embedding scale

### Prosody Analysis

**Purpose**: Analyze rhythm, stress, and intonation patterns.

**Components**:
- **Pitch Variation**: How much pitch changes
- **Rhythm Factor**: Speech rate variation
- **Emphasis Points**: Words that should be stressed
- **Pause Locations**: Natural pause points

**Usage**:
- Informs style generation
- Guides duration prediction
- Affects energy parameters

---

## Performance Optimizations

### 1. Deterministic Seeding

**Purpose**: Ensure voice consistency across generations.

**Implementation**:
```python
seed = 42  # Fixed seed
torch.manual_seed(seed)
torch.cuda.manual_seed_all(seed)
np.random.seed(seed)
random.seed(seed)
```

**Benefits**:
- Same text → Same audio (reproducible)
- Consistent voice across sessions
- Predictable quality

### 2. Lazy Loading

**Purpose**: Defer model loading until first use.

**Configuration**: `TTS_LAZY_LOAD = True`

**Benefits**:
- Faster startup time
- Lower memory usage if TTS not used
- On-demand initialization

### 3. Reference Style Caching

**Purpose**: Precompute reference style once, reuse for all generations.

**Implementation**:
- Computed during `InferenceHandler.__init__()`
- Cached in `StyleApplier._cached_ref_s`
- Cloned for each generation (no recomputation)

**Benefits**:
- Eliminates redundant computation
- Faster synthesis (saves ~50-100ms per generation)

### 4. Adaptive Parameters

**Purpose**: Optimize synthesis parameters based on text length.

**Adaptations**:
- **Length Ratio**: Shorter text → faster (0.87), Longer text → slower (0.82)
- **Chunk Size**: Progressive sizing for optimal throughput
- **Quality Checks**: More aggressive for long audio

### 5. Quality Retry Mechanism

**Purpose**: Retry synthesis if quality is poor.

**Process**:
1. Generate audio
2. Check RMS and peak values
3. If below thresholds, retry with different seed
4. Max retries: 2

**Benefits**:
- Improves reliability
- Handles occasional poor generations
- Ensures minimum quality standards

### 6. Performance Metrics

**Tracked Metrics**:
- **RTF (Real-Time Factor)**: Processing time / audio duration
  - Target: < 1.0 (faster than real-time)
  - Warning: > 0.8
  - Critical: > 1.0
- **TTFB (Time to First Byte)**: Time to first chunk completion
  - Target: < 500ms
- **Throughput**: Characters per second
  - Minimum: 15 chars/sec for real-time
- **Speed Ratio**: Audio duration / processing time
  - Higher = faster synthesis

---

## Integration Flow

### Complete End-to-End Flow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. User Input (Frontend)                                    │
│    - User speaks into microphone                            │
│    - Audio sent via WebSocket                                │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Transcription (Whisper)                                  │
│    - Converts speech to text                                │
│    - Sends text to LLM                                      │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. LLM Generation                                           │
│    - Generates text response                                │
│    - Streams tokens to bridge                               │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. LLM-TTS Bridge                                           │
│    - Accumulates tokens (buffer: 20 tokens)                │
│    - When buffer full, triggers TTS                         │
│    - Sends text chunks to TTS service                        │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. TTS Synthesis                                            │
│    - StyleTTSService.synthesize(text)                      │
│    - InferenceHandler processes text                        │
│    - Generates audio                                        │
│    - Post-processes audio                                   │
│    - Returns WAV bytes                                      │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. Audio Streaming (Backend)                               │
│    - Chunks audio into 1-second pieces                      │
│    - Converts to base64                                     │
│    - Sends via WebSocket                                    │
└──────────────────────┬──────────────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────────────┐
│ 7. Audio Playback (Frontend)                                │
│    - Receives audio chunks                                  │
│    - Decodes base64                                         │
│    - Plays audio via AudioContext                           │
└─────────────────────────────────────────────────────────────┘
```

### WebSocket Message Flow

**LLM → TTS Bridge**:
```json
{
  "type": "llm_token",
  "content": "Hello"
}
```

**TTS → Frontend (Loading)**:
```json
{
  "type": "audio_loading",
  "message": "Synthesizing audio..."
}
```

**TTS → Frontend (Audio Chunk)**:
```json
{
  "type": "audio_chunk",
  "data": "base64_encoded_audio",
  "index": 0
}
```

**TTS → Frontend (Error)**:
```json
{
  "type": "audio_error",
  "message": "Synthesis failed"
}
```

### Error Handling

**TTS Service Not Ready**:
- Attempts lazy initialization
- Falls back gracefully if initialization fails
- Sends error message to frontend

**Synthesis Failures**:
- Catches exceptions
- Logs error details
- Sends error message to frontend
- Continues processing other chunks

**Quality Failures**:
- Retries with different seed (max 2 retries)
- Falls back to empty audio if all retries fail
- Logs warning

---

## Configuration Constants

### Quality Constants (`quality_constants.py`)

```python
# Diffusion Parameters
TTS_EMBEDDING_SCALE = 1.9      # Style strength
TTS_DIFFUSION_STEPS = 8        # Diffusion iterations
TTS_ALPHA = 0.5                # Reference style weight
TTS_BETA = 0.7                 # Predicted style weight

# Audio Quality Thresholds
MIN_AUDIO_RMS = 0.005          # Minimum RMS (too quiet = bad)
MAX_AUDIO_RMS = 0.3            # Maximum RMS (too loud = clipping)
MIN_AUDIO_PEAK = 0.02          # Minimum peak amplitude
QUALITY_RETRY_MAX = 2          # Max retries for poor quality

# Audio Processing
AUDIO_SAMPLE_RATE = 24000      # 24 kHz sample rate
PEAK_NORMALIZATION_TARGET = 0.85  # Target peak level
TARGET_RMS = 0.1               # Target RMS level

# Performance Thresholds
RTF_WARNING_THRESHOLD = 0.8    # Warn if RTF > 0.8
RTF_CRITICAL_THRESHOLD = 1.0   # Critical if RTF > 1.0
MIN_CHARS_PER_SEC = 15.0       # Minimum throughput
TTFB_TARGET_MS = 500           # Target TTFB
```

### Inference Constants (`inference_constants.py`)

```python
# Synthesis Parameters
TTS_TEMPERATURE = 0.0          # Diffusion temperature
TTS_LENGTH_RATIO = 0.85        # Default length ratio

# Adaptive Length Ratios
LENGTH_RATIO_SHORT = 0.87      # Short text (< 100 chars)
LENGTH_RATIO_MEDIUM = 0.85     # Medium text (100-300 chars)
LENGTH_RATIO_LONG = 0.82       # Long text (> 300 chars)

# Text Length Thresholds
TEXT_LENGTH_SHORT = 100
TEXT_LENGTH_MEDIUM = 300
```

### Chunking Constants (`chunking_constants.py`)

```python
TTS_MAX_TEXT_LENGTH = 300      # Max chars per chunk
TTS_TARGET_CHUNK_SIZE = 250    # Target chunk size
TTS_MAX_SENTENCE_LENGTH = 500  # Max sentence length before hard split
```

---

## Summary

Your TTS system is a sophisticated, production-ready text-to-speech pipeline that:

1. **Uses StyleTTS 2**: State-of-the-art neural TTS model
2. **Handles Long Text**: Intelligent chunking with sentence-aware splitting
3. **Ensures Quality**: Multiple artifact removal and enhancement stages
4. **Maintains Consistency**: Deterministic seeding and reference style caching
5. **Optimizes Performance**: Adaptive parameters and lazy loading
6. **Supports Emotion**: Emotion detection and prosody analysis
7. **Integrates Seamlessly**: WebSocket-based streaming with LLM

The system is designed for real-time use with low latency (RTF < 1.0) while maintaining high audio quality and voice consistency.

