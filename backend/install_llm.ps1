Write-Host "Installing LLM dependencies..." -ForegroundColor Green

pip install transformers>=4.40.0
pip install torch>=2.0.0
pip install bitsandbytes>=0.41.0
pip install peft>=0.8.0
pip install accelerate>=0.30.0
pip install huggingface-hub

Write-Host "`nLLM dependencies installed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Downloading model..." -ForegroundColor Yellow
Write-Host "This may take a while (~13GB for Mistral 7B)" -ForegroundColor Yellow
Write-Host ""

python download_model.py

Write-Host "`nInstallation complete!" -ForegroundColor Green

