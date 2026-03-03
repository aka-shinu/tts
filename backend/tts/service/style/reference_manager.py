from typing import Optional, Dict
import torch
from collections import OrderedDict
from ...config.style_constants import REFERENCE_CACHE_SIZE
from .style_extractor import extract_style_embedding


class ReferenceManager:
    def __init__(self, cache_size: int = REFERENCE_CACHE_SIZE):
        self.cache: OrderedDict[str, torch.Tensor] = OrderedDict()
        self.cache_size = cache_size
    
    def load_reference(self, reference_path: str, models_dict: Dict) -> Optional[torch.Tensor]:
        if reference_path in self.cache:
            self.cache.move_to_end(reference_path)
            return self.cache[reference_path]
        
        style_embedding = extract_style_embedding(reference_path, models_dict)
        
        if style_embedding is not None:
            if len(self.cache) >= self.cache_size:
                self.cache.popitem(last=False)
            
            self.cache[reference_path] = style_embedding
        
        return style_embedding
    
    def get_cached_reference(self, key: str) -> Optional[torch.Tensor]:
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        return None
    
    def clear_cache(self):
        self.cache.clear()

