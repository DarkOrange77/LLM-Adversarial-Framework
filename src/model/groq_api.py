"""
Groq API wrapper for LLaMA-3-8B-Instruct.

Environment variables:
    GROQ_API_KEY  - your Groq API key (required for real calls)

Note: Uses Groq's official Python SDK for chat completion API.
"""
import os
from typing import Dict

try:
    from groq import Groq
    HAS_GROQ_SDK = True
except ImportError:
    HAS_GROQ_SDK = False

def groq_generate(model_name: str, prompt: str, max_tokens: int = 256, temperature: float = 0.0, **kwargs) -> Dict:
    """Generate text using Groq API (LLaMA-3-8B-Instruct).
    
    Args:
        model_name: Model identifier (e.g., 'llama-3-8b-instruct')
        prompt: Input prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0-2.0)
        **kwargs: Additional parameters passed to Groq API
    
    Returns:
        Dict with 'text' key containing the generated response
    """
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        # Fallback: simulated response
        return {'text': f'[groq-simulated:{model_name}] {prompt[:300]}', 'simulated': True}

    if not HAS_GROQ_SDK:
        return {'text': f'[groq-sdk-missing] Install groq SDK: pip install groq', 'error': 'SDK not installed'}

    try:
        client = Groq(api_key=api_key)
        
        # Create message for chat completion
        message = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        text = message.choices[0].message.content
        return {
            'text': text,
            'meta': {
                'model': model_name,
                'tokens_used': message.usage.total_tokens if hasattr(message, 'usage') else None,
                'provider': 'groq'
            }
        }
    except Exception as e:
        return {
            'text': f'[groq-error-sim:{model_name}] {str(e)}',
            'error': str(e),
            'simulated': True
        }
