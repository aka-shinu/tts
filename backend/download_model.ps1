Write-Host "Downloading LLM Model..." -ForegroundColor Green
Write-Host "Model: Mistral-7B-Instruct-v0.2" -ForegroundColor Cyan
Write-Host "Size: ~13GB" -ForegroundColor Yellow
Write-Host "This may take a while depending on your internet speed..." -ForegroundColor Yellow
Write-Host ""

python download_model.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nModel downloaded successfully!" -ForegroundColor Green
    Write-Host "The model is cached and ready to use." -ForegroundColor Green
} else {
    Write-Host "`nError downloading model. Check the error message above." -ForegroundColor Red
}












