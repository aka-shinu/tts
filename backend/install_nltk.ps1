# Install NLTK punkt_tab tokenizer for StyleTTS 2

Write-Host "=== Installing NLTK Data ===" -ForegroundColor Cyan
Write-Host ""

Write-Host "Installing NLTK punkt_tab tokenizer..." -ForegroundColor Yellow
python install_nltk_data.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "[OK] NLTK data installed successfully!" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "[FAIL] Failed to install NLTK data" -ForegroundColor Red
    exit 1
}









