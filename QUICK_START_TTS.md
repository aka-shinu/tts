# Quick Start: StyleTTS 2 Setup

## 🚀 Fastest Way to Get Started

### 1. Run Automated Setup (Recommended)
```powershell
cd backend
.\setup_styletts2.ps1
```

This script will:
- ✅ Install all dependencies
- ✅ Clone StyleTTS 2 repository
- ✅ Download models (~2GB)
- ✅ Set up everything automatically

### 2. Verify Setup
```powershell
cd backend
.venv\Scripts\activate
python test_tts.py
```

### 3. Start the Application
```powershell
# Terminal 1: Backend
cd backend
.venv\Scripts\activate
python main.py

# Terminal 2: Frontend
cd frontend
npm run dev
```

## 📋 Manual Setup (If Automated Fails)

### Step 1: Install Dependencies
```powershell
cd backend
.venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Clone Repository
```powershell
git clone https://github.com/yl4579/StyleTTS2.git
```

### Step 3: Download Models
```powershell
# Install gdown
pip install gdown

# Download (~2GB, takes time)
python -c "import gdown; gdown.download('https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq', 'Models.zip')"

# Extract
Expand-Archive -Path Models.zip -DestinationPath Models -Force
Remove-Item Models.zip
```

### Step 4: Install espeak-ng
```powershell
# Using Chocolatey
choco install espeak-ng

# OR download from: https://github.com/espeak-ng/espeak-ng/releases
```

### Step 5: Test
```powershell
python test_tts.py
```

## ✅ What's Implemented

- ✅ Complete TTS module architecture
- ✅ Model loading and initialization
- ✅ Text-to-speech inference
- ✅ Audio processing and streaming
- ✅ Frontend audio player
- ✅ LLM-TTS integration bridge
- ✅ WebSocket audio streaming

## 🎯 What Happens When You Use It

1. **User speaks** → Transcription
2. **LLM generates reply** → Streaming tokens
3. **TTS synthesizes audio** → For each text chunk
4. **Audio streams to frontend** → Real-time playback
5. **User hears the reply** → Natural speech

## 📁 Directory Structure After Setup

```
backend/
├── StyleTTS2/          # Cloned repository
├── Models/             # Downloaded models
│   ├── ASR/
│   ├── F0/
│   ├── PLBERT/
│   └── TTS/
├── tts/                # TTS module (implemented)
│   ├── config/
│   ├── service/
│   └── api/
└── integration/        # LLM-TTS bridge
```

## 🔧 Configuration

Edit `backend/tts/config/tts_settings.py` if needed:
- `TTS_DEVICE`: "cuda:0" or "cpu"
- `TTS_LAZY_LOAD`: True (load on first use)
- `TTS_MODEL_PATH`: Auto-detected, override if needed

## 🐛 Troubleshooting

**"StyleTTS2 directory not found"**
→ Run: `git clone https://github.com/yl4579/StyleTTS2.git backend/StyleTTS2`

**"Models directory not found"**
→ Download and extract models to `backend/Models/`

**"espeak-ng not found"**
→ Install: `choco install espeak-ng` or download from GitHub

**CUDA errors**
→ Set `TTS_DEVICE = "cpu"` in `tts_settings.py` (slower but works)

## 📚 Full Documentation

See `STYLETTS2_SETUP.md` for detailed instructions and troubleshooting.

## 🎉 You're Ready!

Once `test_tts.py` passes all tests, you're ready to use StyleTTS 2!

The system will automatically:
- Load models on first use (if lazy loading enabled)
- Synthesize audio from LLM text
- Stream audio to frontend
- Play audio in real-time











