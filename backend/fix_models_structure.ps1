# Fix Models directory structure
# The zip file extracted to Models/Models/ instead of Models/

Write-Host "Fixing Models directory structure..." -ForegroundColor Cyan

$modelsDir = "Models"
$nestedDir = Join-Path $modelsDir "Models"

if (-not (Test-Path $nestedDir)) {
    Write-Host "No nested Models directory found. Structure may already be correct." -ForegroundColor Yellow
    exit 0
}

Write-Host "Found nested Models directory. Moving contents..." -ForegroundColor Yellow

# Get all items in the nested directory
$items = Get-ChildItem -Path $nestedDir

foreach ($item in $items) {
    $destination = Join-Path $modelsDir $item.Name
    
    if (Test-Path $destination) {
        Write-Host "  Skipping $($item.Name) - already exists" -ForegroundColor Yellow
    } else {
        Write-Host "  Moving $($item.Name)..." -ForegroundColor Green
        Move-Item -Path $item.FullName -Destination $destination
    }
}

# Remove the now-empty nested directory
if ((Get-ChildItem -Path $nestedDir -ErrorAction SilentlyContinue | Measure-Object).Count -eq 0) {
    Remove-Item -Path $nestedDir -Force
    Write-Host "Removed empty nested directory" -ForegroundColor Green
}

Write-Host ""
Write-Host "Checking structure..." -ForegroundColor Cyan

# Check for expected directories
$expectedDirs = @("ASR", "F0", "PLBERT", "TTS", "LJSpeech")

foreach ($dir in $expectedDirs) {
    $path = Join-Path $modelsDir $dir
    if (Test-Path $path) {
        Write-Host "  ✓ $dir found" -ForegroundColor Green
    } else {
        Write-Host "  ✗ $dir not found" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Done! Run 'python test_tts.py' to verify." -ForegroundColor Cyan











