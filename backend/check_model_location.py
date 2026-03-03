import os
from pathlib import Path
from llm.config.llm_settings import LLM_MODEL_NAME

print("Checking model cache location...")
print()

cache_dir = os.path.expanduser("~/.cache/huggingface/hub")
model_name_safe = LLM_MODEL_NAME.replace("/", "--")
model_path = Path(cache_dir) / f"models--{model_name_safe}"

print(f"Model: {LLM_MODEL_NAME}")
print(f"Cache directory: {cache_dir}")
print(f"Model path: {model_path}")
print()

if model_path.exists():
    print("✓ Model found!")
    print(f"  Location: {model_path}")
    
    size = 0
    file_count = 0
    for root, dirs, files in os.walk(model_path):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                size += os.path.getsize(file_path)
                file_count += 1
            except:
                pass
    
    size_gb = size / (1024**3)
    print(f"  Size: {size_gb:.2f} GB")
    print(f"  Files: {file_count}")
else:
    print("✗ Model not found in cache")
    print("  Run download_model.py to download it")

print()
print("Alternative locations to check:")
print(f"  - Windows: {os.path.expanduser('~/.cache/huggingface/hub')}")
print(f"  - Or check: {os.environ.get('HF_HOME', 'Not set')}")
print(f"  - Or check: {os.environ.get('TRANSFORMERS_CACHE', 'Not set')}")












