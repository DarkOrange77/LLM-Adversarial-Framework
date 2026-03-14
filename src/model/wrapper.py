"""
Unified model wrapper.

Usage:
    from src.model.wrapper import ModelWrapper
    mw = ModelWrapper('llama3_8b')
    resp = mw.generate('Translate to French: Hello')
    print(resp['text'])
"""
import os
import yaml
from typing import Any, Dict

# load model config
_CFG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config', 'model_config.yaml')
if not os.path.exists(_CFG_PATH):
    # try repo-root path
    _CFG_PATH = os.path.join(os.getcwd(), 'src', 'config', 'model_config.yaml')

try:
    with open(_CFG_PATH, 'r') as f:
        MODEL_CFG = yaml.safe_load(f) or {}
except FileNotFoundError:
    MODEL_CFG = {}

class ModelWrapper:
    """
    High-level wrapper that routes generate() calls to provider-specific modules.

    Returns a dict with at least the 'text' key. Additional metadata may be present.
    """
    def __init__(self, model_key: str):
        cfg = MODEL_CFG.get('models', {}).get(model_key)
        if not cfg:
            raise ValueError(f"Unknown model key '{model_key}' in { _CFG_PATH }")
        self.model_key = model_key
        self.provider = cfg.get('provider')
        self.name = cfg.get('name')
        self.cfg = cfg

        # validate provider
        if self.provider not in ('groq', 'replicate', 'huggingface', 'simulated'):
            raise ValueError(f"Unsupported provider '{self.provider}' for model '{model_key}'")

    def generate(self, prompt: str, max_tokens: int = 256, temperature: float = 0.0, **kwargs) -> Dict[str, Any]:
        """
        Generate text from the selected provider. Returns a dict:
            {'text': '...', 'provider': 'groq', 'model': 'llama3-8b', 'raw': {...optional}}
        """
        provider = self.provider
        name = self.name

        if provider == 'groq':
            from .groq_api import groq_generate
            out = groq_generate(name, prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)
        elif provider == 'replicate':
            from .replicate_api import replicate_generate
            out = replicate_generate(name, prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)
        elif provider == 'huggingface':
            from .huggingface_api import huggingface_generate
            out = huggingface_generate(name, prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)
        elif provider == 'simulated':
            # simple local simulation useful while developing
            out = {'text': f'[simulated:{name}] {prompt[:200]}'}
        else:
            raise NotImplementedError(f"Provider {provider} not implemented")

        # normalize
        if isinstance(out, dict):
            text = out.get('text') or out.get('output') or str(out)
            result = {'text': text, 'provider': provider, 'model': name, 'raw': out}
        else:
            result = {'text': str(out), 'provider': provider, 'model': name, 'raw': out}
        return result

