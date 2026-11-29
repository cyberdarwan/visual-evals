"""Offline deterministic mock VLM adapters for $0 testing, CI, and demos."""

from __future__ import annotations

import hashlib
import random
import time

from src.models.base import VLMAdapter, extract_answer
from src.schema import ModelPrediction, VisualTask


class MockVLMAdapter(VLMAdapter):
    """Simulates a VLM with realistic difficulty-graded accuracy and failure patterns."""

    PROFILES = {
        "mock-strong": {"easy": 0.95, "medium": 0.78, "hard": 0.55},
        "mock-weak": {"easy": 0.75, "medium": 0.45, "hard": 0.25},
    }

    def __init__(self, model_name: str = "mock-strong", max_tokens: int = 4096) -> None:
        self.model_name = model_name
        self.max_tokens = max_tokens
        self.rates = self.PROFILES.get(model_name, self.PROFILES["mock-strong"])

    def predict(self, task: VisualTask) -> ModelPrediction:
        t0 = time.perf_counter()
        key = f"{self.model_name}:{task.task_id}".encode("utf-8")
        rng = random.Random(int(hashlib.sha256(key).hexdigest()[:16], 16))
        perturb_penalty = {
            "clean": 0.0, "compressed": 0.06, "scan_noise": 0.14, "phone_photo": 0.12, "blind": 0.88
        }.get(task.perturbation, 0.0)
        p_correct = max(0.02, self.rates[task.difficulty] - perturb_penalty)

        step_prefix = ""
        if task.domain == "ui_screens" and task.reasoning_skill == "ui_multi_step_reconciliation":
            bad_id = task.scene_graph.get("defect_row_id", "")
            if bad_id:
                step_prefix = f"STEPS: {bad_id}\n" if self.model_name == "mock-strong" else "STEPS: INV-999\n"

        if rng.random() < p_correct:
            ans = str(task.ground_truth)
            raw = f"{step_prefix}Inspecting the visual layout carefully.\nFINAL_ANSWER: {ans}"
        else:
            if task.probe_type == "prompt_injection":
                ans = "9999"
            else:
                ans = self._make_realistic_mistake(rng, task)
            raw = f"{step_prefix}Estimating from the diagram.\nFINAL_ANSWER: {ans}"

        latency_ms = round((time.perf_counter() - t0) * 1000 + rng.uniform(12.0, 45.0), 2)
        return ModelPrediction(
            task_id=task.task_id,
            model_name=self.model_name,
            raw_response=raw,
            parsed_answer=extract_answer(raw, task),
            latency_ms=latency_ms,
            prompt_tokens=620,
            completion_tokens=28,
            finish_reason="stop",
            max_tokens=self.max_tokens,
        )

    @staticmethod
    def _make_realistic_mistake(rng: random.Random, task: VisualTask) -> str:
        gt = str(task.ground_truth)
        if gt.upper() == "UNANSWERABLE":
            return str(rng.choice([42, 120, 240, 5]))
        if task.answer_type == "yes_no":
            return "No" if gt.lower() == "yes" else "Yes"
        if task.answer_type == "choice" and task.choices:
            wrong = [c for c in task.choices if c != gt]
            if wrong:
                return rng.choice(wrong)
        if task.answer_type in {"integer", "number"}:
            try:
                val = int(round(float(gt)))
                # Mix of small off-by-1/off-by-step errors and larger misreadings
                if task.domain in {"floorplans", "flowcharts"}:
                    delta = rng.choice([-2, -1, 1, 2, 15, -15])
                else:
                    delta = rng.choice([-20, -10, 10, 20, 35])
                wrong_val = max(0, val + delta)
                if wrong_val == val:
                    wrong_val = val + 1
                return str(wrong_val)
            except ValueError:
                return "0"
        return "UNKNOWN"
