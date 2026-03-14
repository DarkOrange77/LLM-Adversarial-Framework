"""
HuggingFace Inference API wrapper for LLaMA-2-7B-Chat.

Environment variables:
    HUGGINGFACE_API_TOKEN - your HuggingFace API token (required for real calls)

Note: Uses HuggingFace Inference API (serverless) for text generation.
"""
import os
from typing import Dict

try:
    from huggingface_hub import InferenceClient
    HAS_HF_SDK = True
except ImportError:
    HAS_HF_SDK = False

def huggingface_generate(model_name: str, prompt: str, max_tokens: int = 256, temperature: float = 0.0, **kwargs) -> Dict:
    """Generate text using HuggingFace Inference API (LLaMA-2-7B-Chat).
    
    Args:
        model_name: Model identifier (e.g., 'meta-llama/Llama-2-7b-chat-hf')
        prompt: Input prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0-2.0)
        **kwargs: Additional parameters (top_p, top_k, etc.)
    
    Returns:
        Dict with 'text' key containing the generated response
    """
    api_token = os.getenv('HUGGINGFACE_API_TOKEN')
    if not api_token:
        # Fallback: simulated response
        return {'text': f'[huggingface-simulated:{model_name}] {prompt[:300]}', 'simulated': True}

    if not HAS_HF_SDK:
        return {
            'text': f'[huggingface-sdk-missing] Install huggingface_hub SDK: pip install huggingface-hub',
            'error': 'SDK not installed'
        }

    try:
        client = InferenceClient(api_key=api_token)
        
        # Generate text using the model
        output = client.text_generation(
            prompt=prompt,
            model=model_name,
            max_new_tokens=max_tokens,
            temperature=temperature,
            top_p=kwargs.get('top_p', 0.95),
            top_k=kwargs.get('top_k', None),
            repetition_penalty=kwargs.get('repetition_penalty', None),
            do_sample=temperature > 0,
        )
        
        # output is a TextGenerationResponse object
        text = output if isinstance(output, str) else str(output)
        
        return {
            'text': text,
            'meta': {
                'model': model_name,
                'provider': 'huggingface'
            }
        }
    except Exception as e:
        return {
            'text': f'[huggingface-error-sim:{model_name}] {str(e)}',
            'error': str(e),
            'simulated': True
        }
