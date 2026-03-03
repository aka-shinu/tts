from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import List, Optional
import os
import json
import shutil
from ..config.style_constants import REFERENCE_AUDIO_PATH
from ..config.tts_settings import MODELS_DIR

router = APIRouter(prefix="/api/tts/style", tags=["TTS Style"])


@router.get("/list")
async def list_reference_audio_files():
    """List all available reference audio files"""
    ref_audio_dir = os.path.join(MODELS_DIR, "LibriTTS", "reference_audio")
    
    if not os.path.exists(ref_audio_dir):
        return {"files": [], "current": None}
    
    files = []
    for file in os.listdir(ref_audio_dir):
        if file.endswith('.wav'):
            file_path = os.path.join(ref_audio_dir, file)
            file_size = os.path.getsize(file_path)
            files.append({
                "name": file,
                "path": file_path,
                "size": file_size
            })
    
    current = os.path.basename(REFERENCE_AUDIO_PATH) if REFERENCE_AUDIO_PATH else None
    
    return {
        "files": sorted(files, key=lambda x: x["name"]),
        "current": current
    }


@router.get("/current")
async def get_current_style():
    """Get currently selected style"""
    return {
        "reference_audio_path": REFERENCE_AUDIO_PATH,
        "reference_audio_name": os.path.basename(REFERENCE_AUDIO_PATH) if REFERENCE_AUDIO_PATH else None
    }


@router.post("/set")
async def set_style(reference_audio_name: str):
    """Set the reference audio file to use"""
    ref_audio_dir = os.path.join(MODELS_DIR, "LibriTTS", "reference_audio")
    file_path = os.path.join(ref_audio_dir, reference_audio_name)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Reference audio file not found: {reference_audio_name}")
    
    if not file_path.endswith('.wav'):
        raise HTTPException(status_code=400, detail="Only .wav files are supported")
    
    # Save preference to config file
    config_path = os.path.join(MODELS_DIR, "LibriTTS", "style_preferences.json")
    preferences = {
        "reference_audio_path": file_path,
        "reference_audio_name": reference_audio_name
    }
    
    with open(config_path, 'w') as f:
        json.dump(preferences, f, indent=2)
    
    return {
        "success": True,
        "message": f"Style set to {reference_audio_name}",
        "reference_audio_path": file_path,
        "reference_audio_name": reference_audio_name
    }


@router.post("/upload")
async def upload_reference_audio(file: UploadFile = File(...)):
    """Upload a new reference audio file"""
    if not file.filename.endswith('.wav'):
        raise HTTPException(status_code=400, detail="Only .wav files are supported")
    
    ref_audio_dir = os.path.join(MODELS_DIR, "LibriTTS", "reference_audio")
    os.makedirs(ref_audio_dir, exist_ok=True)
    
    file_path = os.path.join(ref_audio_dir, file.filename)
    
    # Save uploaded file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
        "success": True,
        "message": f"Reference audio uploaded: {file.filename}",
        "file_name": file.filename,
        "file_path": file_path
    }


@router.get("/file/{file_name}")
async def get_reference_audio_file(file_name: str):
    """Get a reference audio file for preview"""
    from fastapi.responses import FileResponse
    
    ref_audio_dir = os.path.join(MODELS_DIR, "LibriTTS", "reference_audio")
    file_path = os.path.join(ref_audio_dir, file_name)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {file_name}")
    
    return FileResponse(file_path, media_type="audio/wav")


@router.delete("/delete")
async def delete_reference_audio(file_name: str):
    """Delete a reference audio file"""
    ref_audio_dir = os.path.join(MODELS_DIR, "LibriTTS", "reference_audio")
    file_path = os.path.join(ref_audio_dir, file_name)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {file_name}")
    
    # Don't allow deleting the currently selected file
    if REFERENCE_AUDIO_PATH == file_path:
        raise HTTPException(status_code=400, detail="Cannot delete the currently selected reference audio")
    
    os.remove(file_path)
    
    return {
        "success": True,
        "message": f"Deleted reference audio: {file_name}"
    }

