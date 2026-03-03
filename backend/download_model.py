from transformers import AutoTokenizer, AutoModelForCausalLM
from llm.config.llm_settings import LLM_MODEL_NAME
import os

print(f"Downloading model: {LLM_MODEL_NAME}")
print("This may take a while (~13GB for Mistral 7B)...")
print()

try:
    print("Downloading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(
        LLM_MODEL_NAME,
        trust_remote_code=True
    )
    print("Tokenizer downloaded successfully!")
    
    print("\nDownloading model (this is the large file)...")
    model = AutoModelForCausalLM.from_pretrained(
        LLM_MODEL_NAME,
        trust_remote_code=True,
        device_map="cpu"
    )
    print("Model downloaded successfully!")
    
    print(f"\nModel '{LLM_MODEL_NAME}' is now cached and ready to use.")
    print("Location: ~/.cache/huggingface/hub/")
    
except Exception as e:
    print(f"Error downloading model: {e}")
    print("\nYou can also download manually using:")
    print(f"  huggingface-cli download {LLM_MODEL_NAME}")












