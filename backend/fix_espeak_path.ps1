# Fix espeak-ng PATH issue
# Run this if espeak-ng is installed but not detected

Write-Host "Fixing espeak-ng PATH..." -ForegroundColor Cyan

# Refresh PATH from system
$machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
$userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
$env:Path = $machinePath + ";" + $userPath

Write-Host "PATH refreshed" -ForegroundColor Green
Write-Host ""
Write-Host "Testing espeak-ng..." -ForegroundColor Yellow

$espeakPath = Get-Command espeak-ng -ErrorAction SilentlyContinue
if ($espeakPath) {
    Write-Host "[OK] espeak-ng found at: $($espeakPath.Source)" -ForegroundColor Green
} else {
    Write-Host "[FAIL] espeak-ng still not found" -ForegroundColor Red
    Write-Host "Please restart your terminal completely" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Now test with:" -ForegroundColor Cyan
Write-Host '  python -c "from phonemizer import phonemize; print(phonemize(\"test\", language=\"en-us\", backend=\"espeak\", strip=True))"' -ForegroundColor White










