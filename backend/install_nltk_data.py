#!/usr/bin/env python3
"""Install required NLTK data for StyleTTS 2"""

import nltk
import sys

print("Downloading NLTK punkt_tab tokenizer...")
try:
    nltk.download('punkt_tab', quiet=False)
    print("✓ NLTK punkt_tab downloaded successfully")
except Exception as e:
    print(f"✗ Error downloading punkt_tab: {e}")
    sys.exit(1)

print("\nVerifying installation...")
try:
    from nltk.tokenize import word_tokenize
    test_result = word_tokenize("Hello world")
    print(f"✓ NLTK working: {test_result}")
except Exception as e:
    print(f"✗ Error verifying NLTK: {e}")
    sys.exit(1)

print("\n✓ All NLTK data installed successfully!")









