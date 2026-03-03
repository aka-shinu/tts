# StyleTTS 2 Setup Script for Windows
# This script helps set up StyleTTS 2 for the project

Write-Host "=== StyleTTS 2 Setup ===" -ForegroundColor Cyan
Write-Host ""

$ErrorActionPreference = "Stop"

# Check if we're in the backend directory
if (-not (Test-Path "requirements.txt")) {
    Write-Host "Error: Please run this script from the backend directory" -ForegroundColor Red
    exit 1
}

# Step 1: Activate virtual environment
Write-Host "Step 1: Activating virtual environment..." -ForegroundColor Yellow
if (Test-Path ".venv\Scripts\activate.ps1") {
    . .venv\Scripts\activate.ps1
    Write-Host "Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "Warning: Virtual environment not found. Creating one..." -ForegroundColor Yellow
    python -m venv .venv
    . .venv\Scripts\activate.ps1
    Write-Host "Virtual environment created and activated" -ForegroundColor Green
}

# Step 2: Install Python dependencies
Write-Host ""
Write-Host "Step 2: Installing Python dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "Dependencies installed" -ForegroundColor Green

# Step 3: Clone StyleTTS 2 repository
Write-Host ""
Write-Host "Step 3: Cloning StyleTTS 2 repository..." -ForegroundColor Yellow
if (Test-Path "StyleTTS2") {
    Write-Host "StyleTTS2 directory already exists. Skipping clone." -ForegroundColor Yellow
} else {
    git clone https://github.com/yl4579/StyleTTS2.git
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error: Failed to clone StyleTTS 2 repository" -ForegroundColor Red
        Write-Host "Please ensure git is installed and you have internet connection" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "StyleTTS 2 repository cloned" -ForegroundColor Green
}

# Step 4: Install StyleTTS 2 dependencies
Write-Host ""
Write-Host "Step 4: Installing StyleTTS 2 dependencies..." -ForegroundColor Yellow
if (Test-Path "StyleTTS2\requirements.txt") {
    pip install -r StyleTTS2\requirements.txt
    Write-Host "StyleTTS 2 dependencies installed" -ForegroundColor Green
} else {
    Write-Host "Warning: StyleTTS2/requirements.txt not found" -ForegroundColor Yellow
}

# Step 5: Download models
Write-Host ""
Write-Host "Step 5: Downloading pre-trained models..." -ForegroundColor Yellow
Write-Host "This will download ~2GB of model files. This may take a while." -ForegroundColor Yellow
$confirm = Read-Host "Continue? (y/n)"
if ($confirm -eq "y" -or $confirm -eq "Y") {
    if (-not (Test-Path "Models")) {
        New-Item -ItemType Directory -Path "Models" | Out-Null
    }
    
    Write-Host "Downloading models using gdown..." -ForegroundColor Yellow
    python -c "import gdown; gdown.download('https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq', 'Models.zip', quiet=False)"
    
    if (Test-Path "Models.zip") {
        Write-Host "Extracting models..." -ForegroundColor Yellow
        Expand-Archive -Path "Models.zip" -DestinationPath "Models" -Force
        Remove-Item "Models.zip"
        Write-Host "Models extracted successfully" -ForegroundColor Green
    } else {
        Write-Host "Warning: Models.zip not found. Please download manually." -ForegroundColor Yellow
        Write-Host "Download link: https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq" -ForegroundColor Yellow
    }
} else {
    Write-Host "Skipping model download. You can download manually later." -ForegroundColor Yellow
    Write-Host "Download link: https://drive.google.com/uc?id=1K3jt1JEbtohBLUA0X75KLw36TW7U1yxq" -ForegroundColor Yellow
    Write-Host "Extract to: backend/Models/" -ForegroundColor Yellow
}

# Step 6: Install espeak-ng (for phonemizer)
Write-Host ""
Write-Host "Step 6: Installing espeak-ng..." -ForegroundColor Yellow
Write-Host "For Windows, you need to install espeak-ng manually:" -ForegroundColor Yellow
Write-Host "1. Download from: https://github.com/espeak-ng/espeak-ng/releases" -ForegroundColor Yellow
Write-Host "2. Install and add to PATH" -ForegroundColor Yellow
Write-Host "OR use chocolatey: choco install espeak-ng" -ForegroundColor Yellow

# Summary
Write-Host ""
Write-Host "=== Setup Complete ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Ensure espeak-ng is installed and in PATH" -ForegroundColor White
Write-Host "2. Verify Models directory structure:" -ForegroundColor White
Write-Host "   - Models/ASR/best_model.pth.tar" -ForegroundColor White
Write-Host "   - Models/F0/best_model.pth.tar" -ForegroundColor White
Write-Host "   - Models/PLBERT/step_1000000.t7" -ForegroundColor White
Write-Host "   - Models/TTS/best_model.pth.tar" -ForegroundColor White
Write-Host "3. Test the setup by running: python main.py" -ForegroundColor White
Write-Host ""
Write-Host "For detailed instructions, see: STYLETTS2_SETUP.md" -ForegroundColor Cyan











