#!/bin/bash

echo "Installing LLM dependencies..."

pip install transformers>=4.40.0
pip install torch>=2.0.0
pip install bitsandbytes>=0.41.0
pip install peft>=0.8.0
pip install accelerate>=0.30.0

echo ""
echo "LLM dependencies installed successfully!"
echo "Note: First model download may take time (~13GB for Mistral 7B)"












