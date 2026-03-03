# Fix phonemizer to work with espeak-ng on Windows
# phonemizer looks for "espeak" but Windows has "espeak-ng"

Write-Host "=== Fixing phonemizer + espeak-ng ===" -ForegroundColor Cyan
Write-Host ""

$espeakNgPath = "C:\Program Files\eSpeak NG"
$espeakNgExe = "$espeakNgPath\espeak-ng.exe"
$espeakLink = "$espeakNgPath\espeak.exe"
$dllPath = "$espeakNgPath\libespeak-ng.dll"

# Check if espeak-ng exists
if (-not (Test-Path $espeakNgExe)) {
    Write-Host "[FAIL] espeak-ng.exe not found at: $espeakNgExe" -ForegroundColor Red
    Write-Host "Please check your espeak-ng installation" -ForegroundColor Yellow
    exit 1
}

Write-Host "[OK] Found espeak-ng at: $espeakNgExe" -ForegroundColor Green

# Method 1: Create espeak.exe symlink
Write-Host ""
Write-Host "Method 1: Creating espeak.exe symlink..." -ForegroundColor Yellow
if (Test-Path $espeakLink) {
    Write-Host "  [OK] espeak.exe already exists" -ForegroundColor Green
} else {
    try {
        # Try creating symlink (requires admin)
        New-Item -ItemType SymbolicLink -Path $espeakLink -Target $espeakNgExe -Force -ErrorAction Stop | Out-Null
        Write-Host "  [OK] Created espeak.exe symlink" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] Could not create symlink (may need admin): $_" -ForegroundColor Yellow
        Write-Host "  You can create it manually as admin:" -ForegroundColor White
        Write-Host "    New-Item -ItemType SymbolicLink -Path '$espeakLink' -Target '$espeakNgExe'" -ForegroundColor Cyan
    }
}

# Method 2: Set environment variable
Write-Host ""
Write-Host "Method 2: Setting PHONEMIZER_ESPEAK_LIBRARY..." -ForegroundColor Yellow
if (Test-Path $dllPath) {
    $env:PHONEMIZER_ESPEAK_LIBRARY = $dllPath
    Write-Host "  [OK] Set PHONEMIZER_ESPEAK_LIBRARY=$dllPath" -ForegroundColor Green
    
    # Also set for current session
    [System.Environment]::SetEnvironmentVariable("PHONEMIZER_ESPEAK_LIBRARY", $dllPath, "User")
    Write-Host "  [OK] Added to user environment variables" -ForegroundColor Green
} else {
    Write-Host "  [WARN] libespeak-ng.dll not found at: $dllPath" -ForegroundColor Yellow
}

# Method 3: Create espeak.bat wrapper
Write-Host ""
Write-Host "Method 3: Creating espeak.bat wrapper..." -ForegroundColor Yellow
$batPath = "$espeakNgPath\espeak.bat"
if (-not (Test-Path $batPath)) {
    $batContent = "@echo off`n`"$espeakNgExe`" %*"
    Set-Content -Path $batPath -Value $batContent
    Write-Host "  [OK] Created espeak.bat wrapper" -ForegroundColor Green
} else {
    Write-Host "  [OK] espeak.bat already exists" -ForegroundColor Green
}

Write-Host ""
Write-Host "Testing phonemizer..." -ForegroundColor Cyan
python -c "from phonemizer.backend import EspeakBackend; print('EspeakBackend available:', EspeakBackend.is_available())"

Write-Host ""
Write-Host "If still not working, try:" -ForegroundColor Yellow
Write-Host "1. Restart your terminal completely" -ForegroundColor White
Write-Host "2. Run: refreshenv (if using Chocolatey)" -ForegroundColor White
Write-Host "3. Verify PATH includes: $espeakNgPath" -ForegroundColor White










