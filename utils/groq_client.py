"""Shared Groq API helper with automatic active-model selection and fallback."""

from typing import List, Optional, Tuple
from groq import Groq

from utils.config_loader import get_setting

PREFERRED_CHAT_MODELS: List[str] = [
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
]

EXCLUDED_MODEL_KEYWORDS = ("whisper", "guard", "orpheus", "tts", "audio")


def get_groq_client() -> Optional[Groq]:
    api_key = get_setting("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)


def _discover_fallback_chat_models(client: Groq) -> List[str]:
    try:
        models = [m.id for m in client.models.list().data]
        return [
            m
            for m in models
            if not any(bad in m.lower() for bad in EXCLUDED_MODEL_KEYWORDS)
        ]
    except Exception:
        return []


def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 512,
) -> Tuple[str, str]:
    """Run a Groq chat completion using the first available active model.

    Returns (response_text, model_id_used).
    """
    client = get_groq_client()
    if client is None:
        raise ValueError("Groq API key not configured")

    candidates = list(PREFERRED_CHAT_MODELS)
    last_error: Optional[Exception] = None

    for model_id in candidates:
        try:
            resp = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content.strip(), model_id
        except Exception as exc:
            last_error = exc
            if "model_not_found" not in str(exc) and "404" not in str(exc):
                raise

    # Dynamically discover currently active models if preferred list changed
    for model_id in _discover_fallback_chat_models(client):
        if model_id in candidates:
            continue
        try:
            resp = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content.strip(), model_id
        except Exception as exc:
            last_error = exc

    raise last_error or RuntimeError("No active Groq chat models available.")
