from typing import Any
import os


def phonemize_text(text: str, phonemizer: Any) -> str:
    """
    Phonemize text using the EspeakBackend instance.
    The phonemizer should be an EspeakBackend instance from phonemizer.backend.EspeakBackend
    """
    if hasattr(phonemizer, 'phonemize'):
        # EspeakBackend instance
        ps = phonemizer.phonemize([text])
    elif callable(phonemizer):
        # Fallback for function-based phonemizer
        ps = phonemizer([text], language="en-us", backend="espeak", 
                        strip=True, preserve_punctuation=True, with_stress=True)
    else:
        # Try to call as method
        ps = phonemizer.phonemize([text])
    
    return ps[0] if ps else text


def configure_espeak():
    espeak_dll = r"C:\Program Files\eSpeak NG\libespeak-ng.dll"
    if os.path.exists(espeak_dll):
        os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeak_dll

