Write-Host "Checking for installed model..." -ForegroundColor Green
Write-Host ""

$cachePath = "$env:USERPROFILE\.cache\huggingface\hub"
$modelPath = "$cachePath\models--mistralai--Mistral-7B-Instruct-v0.2"

if (Test-Path $modelPath) {
    Write-Host "✓ Model found!" -ForegroundColor Green
    Write-Host "  Location: $modelPath" -ForegroundColor Cyan
    
    $size = (Get-ChildItem -Path $modelPath -Recurse -File | Measure-Object -Property Length -Sum).Sum
    $sizeGB = [math]::Round($size / 1GB, 2)
    $fileCount = (Get-ChildItem -Path $modelPath -Recurse -File).Count
    
    Write-Host "  Size: $sizeGB GB" -ForegroundColor Yellow
    Write-Host "  Files: $fileCount" -ForegroundColor Yellow
} else {
    Write-Host "✗ Model not found" -ForegroundColor Red
    Write-Host "  Expected location: $modelPath" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Run: python download_model.py" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Cache directory: $cachePath" -ForegroundColor Gray












