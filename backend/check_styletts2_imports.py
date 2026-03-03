"""
Check StyleTTS 2 import structure
This helps diagnose import issues
"""

import sys
import os

styletts_dir = os.path.join(os.path.dirname(__file__), "StyleTTS2")

if not os.path.exists(styletts_dir):
    print(f"[FAIL] StyleTTS2 directory not found at: {styletts_dir}")
    sys.exit(1)

sys.path.insert(0, styletts_dir)

print("Checking StyleTTS 2 structure...")
print()

# Check Models
print("1. Checking Models...")
try:
    import Models
    print(f"   [OK] Models imported: {type(Models)}")
    print(f"   Location: {Models.__file__ if hasattr(Models, '__file__') else 'package'}")
    
    if hasattr(Models, '__path__'):
        print(f"   It's a package. Contents:")
        models_path = Models.__path__[0] if hasattr(Models, '__path__') else None
        if models_path:
            files = os.listdir(models_path)
            for f in files[:10]:
                print(f"     - {f}")
    
    # Try to find the actual module
    if hasattr(Models, 'Models'):
        print("   [OK] Found Models.Models")
        from Models.Models import load_ASR_models, load_F0_models, build_model
        print("   [OK] Successfully imported load_ASR_models, load_F0_models, build_model")
    else:
        # Check if there's a Models.py file
        models_py = os.path.join(styletts_dir, "Models.py")
        if os.path.exists(models_py):
            print(f"   [OK] Found Models.py at: {models_py}")
            # Try importing directly
            import importlib.util
            spec = importlib.util.spec_from_file_location("Models", models_py)
            models_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(models_module)
            if hasattr(models_module, 'load_ASR_models'):
                print("   [OK] Models.py contains load_ASR_models")
            else:
                print("   [FAIL] Models.py does not contain load_ASR_models")
                print(f"   Available: {[x for x in dir(models_module) if not x.startswith('_')]}")
        else:
            print("   [FAIL] Could not find Models.py or Models.Models")
            
except Exception as e:
    print(f"   [FAIL] Error: {e}")
    import traceback
    traceback.print_exc()

print()
print("2. Checking Utils.PLBERT...")
try:
    from Utils.PLBERT.util import load_plbert
    print("   [OK] Successfully imported load_plbert")
except Exception as e:
    print(f"   [FAIL] Error: {e}")

print()
print("3. Checking Modules.diffusion...")
try:
    from Modules.diffusion.sampler import DiffusionSampler
    print("   [OK] Successfully imported DiffusionSampler")
except Exception as e:
    print(f"   [FAIL] Error: {e}")

