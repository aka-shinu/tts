# How to Download Full StyleTTS 2 Models

## Current Situation

You have the **LJSpeech checkpoint** (single file, ~643MB), but you need the **full model structure** with separate ASR, F0, PLBERT, and TTS folders.

## Option 1: Automated Download (Recommended)

Run the download script:
```powershell
cd backend
.\download_full_models.ps1
```

This will:
- Download the full models (~2GB)
- Extract to `backend/Models/`
- Verify the structure

## Option 2: Manual Download

### Step 1: Download Models.zip
1. Go to: https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq
2. Or use gdown:
   ```powershell
   pip install gdown
   gdown https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq
   ```

### Step 2: Extract
```powershell
Expand-Archive -Path Models.zip -DestinationPath Models -Force
```

### Step 3: Fix Structure (if needed)
If you get `Models/Models/`, run:
```powershell
Get-ChildItem -Path Models\Models | Move-Item -Destination Models -Force
Remove-Item Models\Models
```

### Step 4: Verify
You should have:
```
Models/
├── ASR/
│   ├── best_model.pth.tar
│   └── config.yaml
├── F0/
│   ├── best_model.pth.tar
│   └── config.yaml
├── PLBERT/
│   └── step_1000000.t7
└── TTS/
    └── best_model.pth.tar
```

## Alternative: Use LJSpeech Checkpoint

If you want to use the LJSpeech checkpoint you already have, the code needs to be updated to handle that format. The LJSpeech checkpoint is a single file that contains everything, but requires different loading logic.

## Which Should You Use?

- **Full Models**: More flexible, standard structure, easier to work with
- **LJSpeech Checkpoint**: Smaller, but requires custom loading code

**Recommendation**: Download the full models for better compatibility.

## Troubleshooting

**Download is slow:**
- The file is ~2GB, be patient
- Use a stable internet connection

**Extraction fails:**
- Check you have enough disk space (~3GB free)
- Try extracting manually with 7-Zip or WinRAR

**Wrong structure:**
- The zip might extract to `Models/Models/`
- Move contents up one level (see Step 3 above)










