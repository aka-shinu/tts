# StyleTTS 2 Model Download Sources

## Official Sources (from README)

According to the official StyleTTS 2 README, models are hosted on **Hugging Face**, NOT Google Drive:

### LJSpeech (Single-Speaker)
- **Official Link**: https://huggingface.co/yl4579/StyleTTS2-LJSpeech/tree/main
- **Size**: ~700MB checkpoint file
- **Contains**: Pre-trained TTS model for single-speaker synthesis

### LibriTTS (Multi-Speaker)
- **Official Link**: https://huggingface.co/yl4579/StyleTTS2-LibriTTS/tree/main
- **Size**: Larger, multi-speaker model
- **Contains**: Pre-trained TTS model for multi-speaker synthesis

## Pre-trained Components

The **ASR, F0, and PLBERT** models are already included in the StyleTTS2 repository:
- **ASR**: `StyleTTS2/Utils/ASR/` (text aligner)
- **F0**: `StyleTTS2/Utils/JDC/` (pitch extractor)
- **PLBERT**: `StyleTTS2/Utils/PLBERT/` (phoneme BERT)

These are part of the cloned repository, so you don't need to download them separately!

## How to Download

### Option 1: Using huggingface_hub (Recommended)
```powershell
pip install huggingface_hub
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='yl4579/StyleTTS2-LJSpeech', local_dir='Models/LJSpeech')"
```

### Option 2: Manual Download
1. Go to: https://huggingface.co/yl4579/StyleTTS2-LJSpeech
2. Download the checkpoint files (usually `epochs_2nd_*.pth`)
3. Place in `backend/Models/LJSpeech/`

### Option 3: Use the Script
```powershell
cd backend
.\download_full_models.ps1
```

## About the Google Drive Link

The Google Drive link (`1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq`) was likely from:
- An older version of the repository
- A community-shared backup
- A different model package

**The official source is Hugging Face**, as stated in the README.

## Model Structure

After downloading from Hugging Face, you'll have:
```
Models/
└── LJSpeech/
    ├── epochs_2nd_00020.pth  (or similar)
    └── config.yml (if included)
```

The ASR, F0, and PLBERT are already in:
```
StyleTTS2/
└── Utils/
    ├── ASR/
    ├── JDC/
    └── PLBERT/
```

## Next Steps

1. Download LJSpeech model from Hugging Face
2. Verify StyleTTS2/Utils/ contains ASR, F0, PLBERT
3. Update the code to use this structure
4. Test with: `python test_tts.py`










