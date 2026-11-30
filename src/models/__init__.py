"""Model adapter factory."""

from __future__ import annotations

from src.models.base import VLMAdapter
from src.models.gemini_vlm import GeminiVLMAdapter
from src.models.mock_vlm import MockVLMAdapter
from src.models.openai_compat import OpenAICompatVLMAdapter


def load_model_adapter(spec: str, delay_seconds: float = 2.0, max_tokens: int = 4096) -> VLMAdapter:
    """Resolve a model spec string into a VLMAdapter instance.

    Supported formats:
      - mock-strong / mock-weak
      - gemini:gemini-2.5-flash
      - openai:gpt-4o-mini
      - openrouter:nvidia/nemotron-3.5-super-vl:free
      - groq:qwen/qwen3.8-27b
    """
    if spec.startswith("mock"):
        return MockVLMAdapter(model_name=spec, max_tokens=max_tokens)
    if ":" not in spec:
        raise ValueError(
            f"Invalid model spec '{spec}'. Use 'mock-strong', 'mock-weak', or '<provider>:<model_id>' (e.g. 'gemini:gemini-2.5-flash')."
        )
    provider, model_id = spec.split(":", 1)
    provider = provider.lower().strip()
    if provider == "gemini":
        return GeminiVLMAdapter(model_id=model_id, delay_seconds=delay_seconds, max_tokens=max_tokens)
    if provider in {"openai", "openrouter", "groq", "ollama"}:
        return OpenAICompatVLMAdapter(
            provider=provider, model_id=model_id, delay_seconds=delay_seconds, max_tokens=max_tokens
        )
    raise ValueError(f"Unknown model provider '{provider}'. Supported: mock, gemini, openai, openrouter, groq, ollama.")
