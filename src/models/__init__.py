"""Model adapter factory."""

from __future__ import annotations

from src.models.base import VLMAdapter
from src.models.gemini_vlm import GeminiVLMAdapter
from src.models.mock_vlm import MockVLMAdapter
from src.models.openai_compat import OpenAICompatVLMAdapter


def load_model_adapter(spec: str, delay_seconds: float = 2.0) -> VLMAdapter:
    """Resolve a model spec string into a VLMAdapter instance.

    Supported formats:
      - mock-strong / mock-weak
      - gemini:gemini-2.5-flash
      - openai:gpt-4o-mini
      - openrouter:qwen/qwen2.5-vl-72b-instruct
      - groq:meta-llama/llama-4-scout-17b-16e-instruct
    """
    if spec.startswith("mock"):
        return MockVLMAdapter(model_name=spec)
    if ":" not in spec:
        raise ValueError(
            f"Invalid model spec '{spec}'. Use 'mock-strong', 'mock-weak', or '<provider>:<model_id>' (e.g. 'gemini:gemini-2.5-flash')."
        )
    provider, model_id = spec.split(":", 1)
    provider = provider.lower().strip()
    if provider == "gemini":
        return GeminiVLMAdapter(model_id=model_id, delay_seconds=delay_seconds)
    if provider in {"openai", "openrouter", "groq"}:
        return OpenAICompatVLMAdapter(provider=provider, model_id=model_id, delay_seconds=delay_seconds)
    raise ValueError(f"Unknown model provider '{provider}'. Supported: mock, gemini, openai, openrouter, groq.")
