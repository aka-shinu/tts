# Download a sample LibriTTS reference audio file
# This is a 3-5 second sample from the LibriTTS dataset

$referenceAudioDir = "Models\LibriTTS"
$referenceAudioPath = "$referenceAudioDir\reference_audio.wav"

if (-not (Test-Path $referenceAudioDir)) {
    New-Item -ItemType Directory -Path $referenceAudioDir -Force | Out-Null
}

if (Test-Path $referenceAudioPath) {
    Write-Host "Reference audio already exists at: $referenceAudioPath" -ForegroundColor Green
    exit 0
}

Write-Host "Downloading LibriTTS reference audio sample..." -ForegroundColor Yellow

# Using a public LibriTTS sample from the dataset
# This is a clean, neutral voice sample suitable for TTS
$downloadUrl = "https://www.openslr.org/resources/60/test-clean.tar.gz"

# Alternative: Download a pre-extracted sample from a reliable source
# For now, we'll create a simple script that downloads from a direct link
# Note: You may need to manually download a sample from LibriTTS dataset

Write-Host ""
Write-Host "Please download a reference audio file manually:" -ForegroundColor Yellow
Write-Host "1. Visit: https://www.openslr.org/60/" -ForegroundColor Cyan
Write-Host "2. Download the LibriTTS dataset (or just a sample)" -ForegroundColor Cyan
Write-Host "3. Extract a 3-5 second .wav file" -ForegroundColor Cyan
Write-Host "4. Save it as: $referenceAudioPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "OR use any clean English speech sample (3-5 seconds, 24kHz, mono)" -ForegroundColor Yellow
Write-Host ""

# Try to download a sample using gdown if available
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd) {
    Write-Host "Attempting to download sample using Python..." -ForegroundColor Yellow
    
    $pythonScript = @"
import os
import sys
import urllib.request
import tempfile

reference_dir = r"$referenceAudioDir"
reference_path = r"$referenceAudioPath"

if not os.path.exists(reference_dir):
    os.makedirs(reference_dir)

# Try to download a sample from a public source
# This is a fallback - user should ideally provide their own
sample_urls = [
    "https://github.com/yl4579/StyleTTS2/raw/main/Demo/reference_audio/LJSpeech/reference.wav",
]

for url in sample_urls:
    try:
        print(f"Trying to download from: {url}")
        urllib.request.urlretrieve(url, reference_path)
        if os.path.exists(reference_path) and os.path.getsize(reference_path) > 0:
            print(f"Successfully downloaded reference audio to: {reference_path}")
            sys.exit(0)
    except Exception as e:
        print(f"Failed to download from {url}: {e}")
        continue

print("Could not download reference audio automatically.")
print(f"Please manually place a 3-5 second .wav file at: {reference_path}")
sys.exit(1)
"@
    
    $tempScript = [System.IO.Path]::GetTempFileName() + ".py"
    $pythonScript | Out-File -FilePath $tempScript -Encoding UTF8
    
    try {
        python $tempScript
        if (Test-Path $referenceAudioPath) {
            Write-Host "Successfully downloaded reference audio!" -ForegroundColor Green
            Remove-Item $tempScript
            exit 0
        }
    } catch {
        Write-Host "Failed to download automatically: $_" -ForegroundColor Red
    } finally {
        if (Test-Path $tempScript) {
            Remove-Item $tempScript
        }
    }
}

Write-Host ""
Write-Host "Reference audio setup incomplete." -ForegroundColor Red
Write-Host "Please provide a reference audio file at: $referenceAudioPath" -ForegroundColor Yellow
exit 1









