"""
Quick script to verify espeak-ng installation
Run this after installing espeak-ng to check if it's working
"""

import subprocess
import shutil
import sys

print("Checking espeak-ng installation...")
print()

# Check if espeak command is in PATH
espeak_path = shutil.which("espeak-ng") or shutil.which("espeak")
if espeak_path:
    print(f"✓ Found espeak at: {espeak_path}")
else:
    print("✗ espeak-ng not found in PATH")
    print("  If you just installed it, try:")
    print("  1. Restart your terminal")
    print("  2. Run 'refreshenv' (if using Chocolatey)")
    print("  3. Check PATH includes espeak-ng installation directory")
    sys.exit(1)

# Test phonemizer
print()
print("Testing phonemizer with espeak backend...")
try:
    import sys
    import subprocess
    
    # Check if phonemizer is installed
    result = subprocess.run([sys.executable, "-c", "import phonemizer"], 
                          capture_output=True, text=True)
    if result.returncode != 0:
        print("✗ phonemizer module not found")
        print("  Installing phonemizer...")
        subprocess.run([sys.executable, "-m", "pip", "install", "phonemizer"], check=True)
        print("  ✓ phonemizer installed")
    
    from phonemizer import phonemize
    result = phonemize("test", language="en-us", backend="espeak", strip=True)
    print(f"✓ Phonemizer working: '{result}'")
    print()
    print("✓ espeak-ng is properly installed and working!")
except ImportError as e:
    print(f"✗ Phonemizer import failed: {e}")
    print()
    print("Installing phonemizer...")
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "phonemizer"], check=True)
    print("✓ Installed. Please run this script again.")
    sys.exit(1)
except Exception as e:
    print(f"✗ Phonemizer test failed: {e}")
    print()
    print("Troubleshooting:")
    print("1. Make sure virtual environment is activated: .venv\\Scripts\\activate")
    print("2. Install phonemizer: pip install phonemizer")
    print("3. Make sure espeak-ng is in your PATH")
    print("4. Restart your terminal after installation")
    sys.exit(1)

