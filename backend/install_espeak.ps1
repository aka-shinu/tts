# Install espeak-ng for Windows
# This script helps install espeak-ng which is required for phonemizer

Write-Host "=== Installing espeak-ng ===" -ForegroundColor Cyan
Write-Host ""

# Check if Chocolatey is installed
$chocoInstalled = Get-Command choco -ErrorAction SilentlyContinue

if ($chocoInstalled) {
    Write-Host "Chocolatey found. Installing espeak-ng..." -ForegroundColor Yellow
    choco install espeak-ng -y
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] espeak-ng installed successfully" -ForegroundColor Green
        Write-Host ""
        Write-Host "Refreshing PATH..." -ForegroundColor Yellow
        $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
        $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path = $machinePath + ";" + $userPath
        Write-Host "[OK] PATH refreshed" -ForegroundColor Green
    } else {
        Write-Host "[FAIL] Installation failed" -ForegroundColor Red
    }
} else {
    Write-Host "Chocolatey not found. Manual installation required." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Option 1: Install Chocolatey first" -ForegroundColor Cyan
    Write-Host "  Run: Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))" -ForegroundColor White
    Write-Host ""
    Write-Host "Option 2: Manual download" -ForegroundColor Cyan
    Write-Host "  1. Download from: https://github.com/espeak-ng/espeak-ng/releases" -ForegroundColor White
    Write-Host "  2. Extract to a folder (e.g., C:\espeak-ng)" -ForegroundColor White
    Write-Host "  3. Add to PATH: Add C:\espeak-ng\command_line to your system PATH" -ForegroundColor White
    Write-Host ""
    Write-Host "After installation, restart your terminal and run: python test_tts.py" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "To verify installation, run:" -ForegroundColor Cyan
Write-Host '  python -c "from phonemizer import phonemize; print(phonemize(\"test\", language=\"en-us\", backend=\"espeak\", strip=True))"' -ForegroundColor White

