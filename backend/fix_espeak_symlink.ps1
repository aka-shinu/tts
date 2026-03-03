# Create espeak symlink for phonemizer compatibility
# phonemizer looks for "espeak" but Windows has "espeak-ng"

Write-Host "Creating espeak symlink for phonemizer..." -ForegroundColor Cyan

$espeakNgPath = "C:\Program Files\eSpeak NG\espeak-ng.exe"
$espeakLinkPath = "C:\Program Files\eSpeak NG\espeak.exe"

if (-not (Test-Path $espeakNgPath)) {
    Write-Host "[FAIL] espeak-ng.exe not found at: $espeakNgPath" -ForegroundColor Red
    Write-Host "Please check your espeak-ng installation location" -ForegroundColor Yellow
    exit 1
}

# Check if link already exists
if (Test-Path $espeakLinkPath) {
    Write-Host "[OK] espeak.exe symlink already exists" -ForegroundColor Green
} else {
    # Create symlink (requires admin)
    Write-Host "Creating symlink (requires admin privileges)..." -ForegroundColor Yellow
    
    try {
        # Try creating symlink
        New-Item -ItemType SymbolicLink -Path $espeakLinkPath -Target $espeakNgPath -Force | Out-Null
        Write-Host "[OK] Symlink created successfully" -ForegroundColor Green
    } catch {
        Write-Host "[FAIL] Could not create symlink: $_" -ForegroundColor Red
        Write-Host ""
        Write-Host "Alternative solution:" -ForegroundColor Yellow
        Write-Host "1. Run PowerShell as Administrator" -ForegroundColor White
        Write-Host "2. Run this command:" -ForegroundColor White
        Write-Host "   New-Item -ItemType SymbolicLink -Path '$espeakLinkPath' -Target '$espeakNgPath'" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "OR add espeak-ng directory to PATH and create espeak.bat:" -ForegroundColor Yellow
        Write-Host '   @echo off' -ForegroundColor White
        Write-Host '   "C:\Program Files\eSpeak NG\espeak-ng.exe" %*' -ForegroundColor White
    }
}

Write-Host ""
Write-Host "Testing phonemizer detection..." -ForegroundColor Cyan
python -c "from phonemizer.backend import EspeakBackend; print('Available:', EspeakBackend.is_available())"










