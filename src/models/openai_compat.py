"""Universal OpenAI-compatible VLM adapter (supports OpenAI, OpenRouter, and Groq)."""

from __future__ import annotations

import base64
import os
import time
from pathlib import Path

from src.models.base import VLMAdapter, build_prompt, extract_answer
from src.schema import ModelPrediction, VisualTask

PROVIDER_CONFIG = {
    "openai": ("OPENAI_API_KEY", None),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1"),
    "ollama": ("OLLAMA_API_KEY", "http://localhost:11434/v1"),
}


class OpenAICompatVLMAdapter(VLMAdapter):
    """Evaluates vision models over any OpenAI-compatible chat completions API (including local Ollama)."""

    def __init__(
        self,
        provider: str,
        model_id: str,
        api_key: str | None = None,
        delay_seconds: float = 1.5,
        max_retries: int = 3,
        max_tokens: int = 4096,
    ) -> None:
        if provider not in PROVIDER_CONFIG:
            raise ValueError(f"Unsupported provider '{provider}'. Choose from: {', '.join(PROVIDER_CONFIG)}")
        env_var, base_url = PROVIDER_CONFIG[provider]
        if provider == "ollama":
            base_url = os.getenv("OLLAMA_BASE_URL", base_url)
        self.provider = provider
        self.model_id = model_id
        self.model_name = f"{provider}:{model_id}"
        self.api_key = api_key or os.getenv(env_var, "") or ("ollama" if provider == "ollama" else "")
        self.delay_seconds = 0.0 if provider == "ollama" else delay_seconds
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        if not self.api_key:
            raise ValueError(f"{env_var} is not set. Add it to .env or export {env_var}.")

        from openai import OpenAI

        kwargs = {"api_key": self.api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self._client = OpenAI(**kwargs)
        self._last_call = 0.0

    def predict(self, task: VisualTask) -> ModelPrediction:
        elapsed = time.perf_counter() - self._last_call
        if self._last_call > 0 and elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)

        prompt = build_prompt(task)
        b64_img = base64.b64encode(Path(task.image_path).read_bytes()).decode("ascii")
        t0 = time.perf_counter()
        last_error: str | None = None

        for attempt in range(self.max_retries):
            try:
                resp = self._client.chat.completions.create(
                    model=self.model_id,
                    temperature=0.0,
                    max_tokens=self.max_tokens,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/png;base64,{b64_img}"},
                                },
                            ],
                        }
                    ],
                )
                self._last_call = time.perf_counter()
                latency_ms = round((self._last_call - t0) * 1000, 2)
                choice = resp.choices[0]
                raw = (choice.message.content or "").strip()
                finish_reason = str(getattr(choice, "finish_reason", "stop") or "stop")
                usage = getattr(resp, "usage", None)
                p_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
                c_tok = int(getattr(usage, "completion_tokens", 0) or 0)
                return ModelPrediction(
                    task_id=task.task_id,
                    model_name=self.model_name,
                    raw_response=raw,
                    parsed_answer=extract_answer(raw, task),
                    latency_ms=latency_ms,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    finish_reason=finish_reason,
                    max_tokens=self.max_tokens,
                )
            except Exception as exc:
                last_error = str(exc)
                if any(code in last_error for code in ("401", "403", "invalid_api_key", "free-models-per-day")):
                    break
                if attempt < self.max_retries - 1:
                    is_429 = "429" in last_error or "rate_limit" in last_error.lower()
                    wait_s = (35.0 * (attempt + 1)) if is_429 else min(15.0, (2 ** attempt) * 2.5)
                    time.sleep(wait_s)

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return ModelPrediction(
            task_id=task.task_id,
            model_name=self.model_name,
            raw_response="",
            parsed_answer="",
            latency_ms=latency_ms,
            finish_reason="error",
            max_tokens=self.max_tokens,
            error=last_error,
        )
