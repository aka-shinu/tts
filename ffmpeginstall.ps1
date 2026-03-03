# Check for Administrator privileges
if (!([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Warning "Please run this script as Administrator to update the System PATH."
    Break
}

# Configuration
$ffmpegUrl = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
$installDir = "C:\ffmpeg"
$tempZip = "$env:TEMP\ffmpeg.zip"

# 1. Download FFmpeg
Write-Host "Downloading FFmpeg from gyan.dev..." -ForegroundColor Cyan
Invoke-WebRequest -Uri $ffmpegUrl -OutFile $tempZip

# 2. Extract Files
Write-Host "Extracting files..." -ForegroundColor Cyan
if (Test-Path $installDir) {
    Remove-Item -Path $installDir -Recurse -Force
}
Expand-Archive -Path $tempZip -DestinationPath "$env:TEMP\ffmpeg_extracted" -Force

# 3. Move and Rename to C:\ffmpeg
$extractedFolder = Get-ChildItem "$env:TEMP\ffmpeg_extracted" | Select-Object -First 1
Move-Item -Path $extractedFolder.FullName -Destination $installDir -Force

# 4. Clean up temp files
Remove-Item $tempZip -Force
Remove-Item "$env:TEMP\ffmpeg_extracted" -Recurse -Force

# 5. Add to PATH (Permanent System Variable)
$binPath = "$installDir\bin"
$currentPath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")

if ($currentPath -notlike "*$binPath*") {
    Write-Host "Adding FFmpeg to System PATH..." -ForegroundColor Cyan
    [System.Environment]::SetEnvironmentVariable("Path", "$currentPath;$binPath", "Machine")
} else {
    Write-Host "FFmpeg is already in the System PATH." -ForegroundColor Green
}

# 6. Verification
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "Please close this window and open a NEW terminal to test command: ffmpeg -version" -ForegroundColor Yellow