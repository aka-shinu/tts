from typing import Dict, Any
import torch
from nltk.tokenize import word_tokenize
from .phonemizer_wrapper import phonemize_text, configure_espeak
from ..text_enhancer import enhance_text_for_speech


def process_text_for_synthesis(
    text: str,
    phonemizer: Any,
    text_cleaner: Any,
    device: torch.device
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """
    Process text for TTS synthesis: enhance, phonemize, tokenize.
    
    Args:
        text: Input text
        phonemizer: Phonemizer instance
        text_cleaner: TextCleaner instance
        device: PyTorch device
        
    Returns:
        Tuple of (tokens, input_lengths, text_mask)
    """
    # Preserve quotes - they may contain tone changes (sarcasm, emphasis, dialogue)
    # StyleTTS 2 can handle quotes and may change tone appropriately
    text = enhance_text_for_speech(text.strip())
    if not text:
        return None, None, None
    
    configure_espeak()
    
    phonemized = phonemize_text(text, phonemizer)
    ps = word_tokenize(phonemized)
    ps = ' '.join(ps)
    
    tokens = text_cleaner(ps)
    tokens.insert(0, 0)
    tokens = torch.LongTensor(tokens).to(device).unsqueeze(0)
    
    input_lengths = torch.LongTensor([tokens.shape[-1]]).to(device)
    
    import os
    import sys
    styletts_dir = os.path.join(os.path.dirname(__file__), "../../../../StyleTTS2")
    if os.path.exists(styletts_dir) and styletts_dir not in sys.path:
        sys.path.insert(0, styletts_dir)
    
    try:
        import importlib.util
        utils_path = os.path.join(styletts_dir, "utils.py")
        if os.path.exists(utils_path):
            spec = importlib.util.spec_from_file_location("styletts_utils", utils_path)
            styletts_utils = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(styletts_utils)
            length_to_mask = styletts_utils.length_to_mask
        else:
            from utils import length_to_mask
    except ImportError:
        from utils import length_to_mask
    
    text_mask = length_to_mask(input_lengths).to(device)
    
    return tokens, input_lengths, text_mask

