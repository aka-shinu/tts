# Quick install script for StyleTTS 2 dependencies
# For full setup, use: .\setup_styletts2.ps1

Write-Host "Installing StyleTTS 2 dependencies..." -ForegroundColor Cyan

if (Test-Path ".venv\Scripts\activate.ps1") {
    . .venv\Scripts\activate.ps1
} else {
    Write-Host "Virtual environment not found. Please create one first." -ForegroundColor Red
    exit 1
}

pip install -r requirements.txt

Write-Host ""
Write-Host "Dependencies installed!" -ForegroundColor Green
Write-Host ""
Write-Host "For complete setup, run: .\setup_styletts2.ps1" -ForegroundColor Yellow
Write-Host "Or follow the guide: STYLETTS2_SETUP.md" -ForegroundColor Yellow

