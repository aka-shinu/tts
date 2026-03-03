Write-Host "Installing PyTorch with CUDA support..." -ForegroundColor Green
Write-Host ""

Write-Host "Checking NVIDIA driver..." -ForegroundColor Yellow
nvidia-smi

Write-Host ""
Write-Host "Installing PyTorch with CUDA 12.1 (recommended for RTX 4060)..." -ForegroundColor Cyan
pip uninstall torch torchvision torchaudio -y
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

Write-Host ""
Write-Host "Verifying installation..." -ForegroundColor Yellow
python check_cuda.py

Write-Host ""
Write-Host "If CUDA is still not available, try:" -ForegroundColor Yellow
Write-Host "  - CUDA 11.8: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118" -ForegroundColor Gray
Write-Host "  - CUDA 12.4: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124" -ForegroundColor Gray












