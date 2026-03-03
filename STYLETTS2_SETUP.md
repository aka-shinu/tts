# StyleTTS 2 Complete Setup Guide

## Overview
This guide will help you set up StyleTTS 2 for text-to-speech synthesis in the application.

## Prerequisites
- Python 3.7+
- CUDA-compatible GPU (recommended) or CPU
- Git
- Windows 10/11 or Linux

## Quick Setup (Windows)

### Option 1: Automated Setup Script
```powershell
cd backend
.\setup_styletts2.ps1
```

### Option 2: Manual Setup

#### Step 1: Install Dependencies
```powershell
cd backend
.venv\Scripts\activate
pip install -r requirements.txt
```

#### Step 2: Clone StyleTTS 2 Repository
```powershell
cd backend
git clone https://github.com/yl4579/StyleTTS2.git
```

#### Step 3: Install StyleTTS 2 Dependencies
```powershell
pip install -r StyleTTS2\requirements.txt
```

#### Step 4: Download Pre-trained Models
```powershell
# Install gdown if not already installed
pip install gdown

# Download models (~2GB)
python -c "import gdown; gdown.download('https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq', 'Models.zip', quiet=False)"

# Extract models
Expand-Archive -Path Models.zip -DestinationPath Models -Force
Remove-Item Models.zip
```

#### Step 5: Install espeak-ng (Required for Phonemizer)

**Windows:**
```powershell
# Using Chocolatey (recommended)
choco install espeak-ng

# OR download manually from:
# https://github.com/espeak-ng/espeak-ng/releases
# Add to PATH after installation
```

**Linux:**
```bash
sudo apt-get install espeak-ng
```

#### Step 6: Verify Directory Structure
```
backend/
├── StyleTTS2/          # Cloned repository
├── Models/             # Extracted models
│   ├── ASR/
│   │   ├── best_model.pth.tar
│   │   └── config.yaml
│   ├── F0/
│   │   ├── best_model.pth.tar
│   │   └── config.yaml
│   ├── PLBERT/
│   │   └── step_1000000.t7
│   └── TTS/
│       └── best_model.pth.tar
└── tts/                # TTS module
```

## Configuration

### Update TTS Settings (if needed)
Edit `backend/tts/config/tts_settings.py`:
```python
# Paths are auto-detected, but you can override:
TTS_MODEL_PATH = "path/to/Models"  # Default: backend/Models
TTS_DEVICE = "cuda:0"              # or "cpu"
TTS_LAZY_LOAD = True               # Load on first use
```

## Testing

### Test Model Loading
```powershell
cd backend
.venv\Scripts\activate
python -c "from tts.service.styletts_service import StyleTTSService; s = StyleTTSService(); s.initialize(); print('Success!' if s.is_ready() else 'Failed')"
```

### Test Full Integration
1. Start backend:
```powershell
cd backend
.venv\Scripts\activate
python main.py
```

2. Start frontend:
```powershell
cd frontend
npm run dev
```

3. Test transcription → LLM → TTS flow

## Troubleshooting

### Issue: "StyleTTS 2 directory not found"
**Solution:** Ensure StyleTTS2 is cloned in `backend/StyleTTS2/`
```powershell
cd backend
git clone https://github.com/yl4579/StyleTTS2.git
```

### Issue: "Model directory not found"
**Solution:** Download and extract models to `backend/Models/`
```powershell
# Download
python -c "import gdown; gdown.download('https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq', 'Models.zip')"

# Extract
Expand-Archive -Path Models.zip -DestinationPath Models -Force
```

### Issue: "espeak-ng not found" or Phonemizer errors
**Solution:** Install espeak-ng and add to PATH
- Windows: `choco install espeak-ng` or download from GitHub releases
- Linux: `sudo apt-get install espeak-ng`

### Issue: CUDA out of memory
**Solution:** 
1. Use CPU mode (slower): Set `TTS_DEVICE = "cpu"` in `tts_settings.py`
2. Reduce batch size in `model_constants.py`
3. Process shorter text chunks

### Issue: Import errors
**Solution:** Ensure all dependencies are installed
```powershell
pip install -r requirements.txt
pip install -r StyleTTS2\requirements.txt
```

### Issue: Model loading fails
**Solution:** Check model files exist and are not corrupted
```powershell
# Verify all required files exist
Test-Path Models\ASR\best_model.pth.tar
Test-Path Models\F0\best_model.pth.tar
Test-Path Models\PLBERT\step_1000000.t7
Test-Path Models\TTS\best_model.pth.tar
```

## Architecture

### Backend Flow
1. **LLM Streaming** → Generates text tokens
2. **LLM-TTS Bridge** → Accumulates tokens into chunks
3. **TTS Service** → Synthesizes audio for each chunk
4. **Audio Processor** → Converts to WAV format
5. **WebSocket** → Sends audio chunks to frontend

### Frontend Flow
1. **WebSocket** → Receives audio chunks
2. **Audio Player** → Decodes base64 audio
3. **Audio Queue** → Manages playback queue
4. **Web Audio API** → Plays audio

## Performance Tips

1. **GPU Acceleration**: Ensure CUDA is available for faster inference
2. **Lazy Loading**: Models load on first use (set `TTS_LAZY_LOAD = True`)
3. **Chunk Size**: Adjust `buffer_threshold` in `llm_tts_bridge.py` for balance between latency and quality
4. **Text Length**: Limit text chunks to `TTS_MAX_TEXT_LENGTH` (default: 500 chars)

## Model Information

- **ASR Model**: Automatic Speech Recognition for style extraction
- **F0 Model**: Fundamental frequency (pitch) prediction
- **PLBERT**: Phoneme-level BERT for text encoding
- **TTS Model**: Main text-to-speech synthesis model

## Resources

- **StyleTTS 2 GitHub**: https://github.com/yl4579/StyleTTS2
- **Paper**: https://arxiv.org/abs/2306.05791
- **Model Download**: https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq
- **espeak-ng**: https://github.com/espeak-ng/espeak-ng

## Next Steps

After setup:
1. ✅ Verify models are loaded correctly
2. ✅ Test TTS synthesis with sample text
3. ✅ Integrate with LLM streaming
4. ✅ Test end-to-end: Transcription → LLM → TTS
5. ✅ Adjust parameters for your use case

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review error messages in console
3. Verify all prerequisites are met
4. Check StyleTTS 2 repository issues for known problems
