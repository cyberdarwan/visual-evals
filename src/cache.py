"""Content-addressed disk cache for VLM predictions (zero-cost resumes & re-grading)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from src.models.base import build_prompt
from src.schema import ModelPrediction, VisualTask


class PredictionCache:
    """Caches VLM responses on disk keyed by SHA-256(model_name + image_bytes + prompt)."""

    def __init__(self, cache_path: Path) -> None:
        self.cache_path = cache_path
        self._store: dict[str, dict] = {}
        if cache_path.exists():
            try:
                self._store = json.loads(cache_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self._store = {}

    @staticmethod
    def make_key(model_name: str, task: VisualTask) -> str:
        img_bytes = Path(task.image_path).read_bytes()
        prompt = build_prompt(task).encode("utf-8")
        h = hashlib.sha256()
        h.update(model_name.encode("utf-8"))
        h.update(b"::")
        h.update(prompt)
        h.update(b"::")
        h.update(img_bytes)
        return h.hexdigest()

    def get(self, model_name: str, task: VisualTask) -> ModelPrediction | None:
        key = self.make_key(model_name, task)
        row = self._store.get(key)
        if not row or row.get("error"):
            return None
        return ModelPrediction(
            task_id=task.task_id,
            model_name=model_name,
            raw_response=row["raw_response"],
            parsed_answer=row["parsed_answer"],
            latency_ms=float(row.get("latency_ms", 0.0)),
            prompt_tokens=int(row.get("prompt_tokens", 0)),
            completion_tokens=int(row.get("completion_tokens", 0)),
            cached=True,
            error=None,
        )

    def put(self, model_name: str, task: VisualTask, pred: ModelPrediction) -> None:
        if pred.error:
            return  # Never cache transient API errors
        key = self.make_key(model_name, task)
        self._store[key] = {
            "raw_response": pred.raw_response,
            "parsed_answer": pred.parsed_answer,
            "latency_ms": pred.latency_ms,
            "prompt_tokens": pred.prompt_tokens,
            "completion_tokens": pred.completion_tokens,
        }
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self._store, indent=2), encoding="utf-8")
