"""Google Gemini VLM adapter via official google-genai SDK."""

from __future__ import annotations

import os
import time
from pathlib import Path

from src.models.base import VLMAdapter, build_prompt, extract_answer
from src.schema import ModelPrediction, VisualTask


class GeminiVLMAdapter(VLMAdapter):
    """Evaluates Google Gemini vision models (e.g. gemini-2.5-flash, gemini-2.5-flash-lite)."""

    def __init__(
        self,
        model_id: str = "gemini-2.5-flash",
        api_key: str | None = None,
        delay_seconds: float = 2.0,
        max_retries: int = 3,
        max_tokens: int = 4096,
    ) -> None:
        self.model_id = model_id
        self.model_name = f"gemini:{model_id}"
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.delay_seconds = delay_seconds
        self.max_retries = max_retries
        self.max_tokens = max_tokens
        if not self.api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. Add it to .env or export GEMINI_API_KEY before running Gemini models."
            )
        from google import genai
        from google.genai import types

        self._genai = genai
        self._types = types
        self._client = genai.Client(api_key=self.api_key)
        self._last_call = 0.0

    def predict(self, task: VisualTask) -> ModelPrediction:
        elapsed = time.perf_counter() - self._last_call
        if self._last_call > 0 and elapsed < self.delay_seconds:
            time.sleep(self.delay_seconds - elapsed)

        prompt = build_prompt(task)
        image_bytes = Path(task.image_path).read_bytes()
        t0 = time.perf_counter()
        last_error: str | None = None

        for attempt in range(self.max_retries):
            try:
                response = self._client.models.generate_content(
                    model=self.model_id,
                    contents=[
                        self._types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
                        prompt,
                    ],
                    config=self._types.GenerateContentConfig(
                        temperature=0.0,
                        max_output_tokens=self.max_tokens,
                    ),
                )
                self._last_call = time.perf_counter()
                latency_ms = round((self._last_call - t0) * 1000, 2)
                raw = (response.text or "").strip()
                usage = getattr(response, "usage_metadata", None)
                p_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
                c_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
                cands = getattr(response, "candidates", None) or []
                fr_raw = str(getattr(cands[0], "finish_reason", "stop")).lower() if cands else "stop"
                finish_reason = "length" if "max_tokens" in fr_raw or "length" in fr_raw else "stop"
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
                low = last_error.lower()
                if "401" in low or "403" in low or "api_key_invalid" in low or "permission_denied" in low:
                    break
                if "429" in low or "resource_exhausted" in low or "rate" in low:
                    backoff = 35.0 * (attempt + 1)
                else:
                    backoff = min(20.0, (2 ** attempt) * 3.0)
                if attempt < self.max_retries - 1:
                    time.sleep(backoff)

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
