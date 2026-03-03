# Download StyleTTS 2 Models from Official Hugging Face Repository
# Official source: https://huggingface.co/yl4579/StyleTTS2-LJSpeech

Write-Host "=== Downloading StyleTTS 2 Models ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Official source: Hugging Face" -ForegroundColor Yellow
Write-Host "  LJSpeech: https://huggingface.co/yl4579/StyleTTS2-LJSpeech" -ForegroundColor White
Write-Host "  LibriTTS: https://huggingface.co/yl4579/StyleTTS2-LibriTTS" -ForegroundColor White
Write-Host ""
Write-Host "This will download the LJSpeech checkpoint (~700MB)" -ForegroundColor Yellow
Write-Host "Note: The Utils folder in StyleTTS2 contains ASR, F0, and PLBERT models" -ForegroundColor Yellow
Write-Host ""

$confirm = Read-Host "Continue? (y/n)"
if ($confirm -ne "y" -and $confirm -ne "Y") {
    Write-Host "Cancelled." -ForegroundColor Yellow
    exit 0
}

# Install huggingface_hub if not available
try {
    python -c "import huggingface_hub" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing huggingface_hub..." -ForegroundColor Yellow
        pip install huggingface_hub
    }
} catch {
    Write-Host "Installing huggingface_hub..." -ForegroundColor Yellow
    pip install huggingface_hub
}

# Create Models directory if it doesn't exist
if (-not (Test-Path "Models")) {
    New-Item -ItemType Directory -Path "Models" | Out-Null
}

Write-Host ""
Write-Host "Downloading LJSpeech model from Hugging Face..." -ForegroundColor Yellow
Write-Host ""

# Download from Hugging Face
$repoId = "yl4579/StyleTTS2-LibriTTS"
$outputDir = "Models\LibriTTS"

Write-Host "Downloading from Hugging Face repository: $repoId" -ForegroundColor Cyan
python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='$repoId', local_dir='$outputDir', local_dir_use_symlinks=False)"

if (Test-Path $outputDir) {
    Write-Host ""
    Write-Host "Verifying download..." -ForegroundColor Cyan
    
    $files = Get-ChildItem -Path $outputDir -File
    if ($files.Count -gt 0) {
        Write-Host "  [OK] Downloaded $($files.Count) files" -ForegroundColor Green
        foreach ($file in $files) {
            $sizeMB = [math]::Round($file.Length / 1MB, 1)
            Write-Host "    - $($file.Name) ($sizeMB MB)" -ForegroundColor White
        }
        
        Write-Host ""
        Write-Host "[OK] Models downloaded successfully!" -ForegroundColor Green
        Write-Host ""
        Write-Host "Note: ASR, F0, and PLBERT models are in StyleTTS2/Utils/" -ForegroundColor Yellow
        Write-Host "  - ASR: StyleTTS2/Utils/ASR/" -ForegroundColor White
        Write-Host "  - F0: StyleTTS2/Utils/JDC/" -ForegroundColor White
        Write-Host "  - PLBERT: StyleTTS2/Utils/PLBERT/" -ForegroundColor White
        Write-Host ""
        Write-Host "Next steps:" -ForegroundColor Cyan
        Write-Host "1. Run: python test_tts.py" -ForegroundColor White
        Write-Host "2. Verify all tests pass" -ForegroundColor White
    } else {
        Write-Host "  [FAIL] No files found in $outputDir" -ForegroundColor Red
    }
} else {
    Write-Host ""
    Write-Host "[FAIL] Download failed. Try manual download:" -ForegroundColor Red
    Write-Host "1. Go to: https://huggingface.co/yl4579/StyleTTS2-LJSpeech" -ForegroundColor White
    Write-Host "2. Download the checkpoint files" -ForegroundColor White
    Write-Host "3. Place them in backend/Models/LJSpeech/" -ForegroundColor White
    Write-Host ""
    Write-Host "Or use Python:" -ForegroundColor Cyan
    Write-Host '  from huggingface_hub import snapshot_download' -ForegroundColor White
    Write-Host '  snapshot_download(repo_id="yl4579/StyleTTS2-LJSpeech", local_dir="Models/LJSpeech")' -ForegroundColor White
}

