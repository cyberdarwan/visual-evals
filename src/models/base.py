"""Base interface and prompt utilities for VLM adapters."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod

from src.schema import ModelPrediction, VisualTask


def build_prompt(task: VisualTask) -> str:
    """Create a standardized, zero-ambiguity evaluation prompt."""
    return (
        "You are taking a visual reasoning benchmark exam. Inspect the attached image carefully.\n"
        f"Question: {task.question}\n"
        f"Formatting rule: {task.answer_format_hint}\n"
        "You may think briefly, then end your response with a single line in the exact format:\n"
        "FINAL_ANSWER: <your answer>"
    )


def extract_answer(raw_text: str, task: VisualTask) -> str:
    """Extract the final answer cleanly from a VLM response."""
    if not raw_text:
        return ""
    text = raw_text.strip()

    # 1. Explicit FINAL_ANSWER: marker (last occurrence wins)
    matches = re.findall(r"FINAL_ANSWER\s*:\s*(.+)", text, flags=re.IGNORECASE)
    if matches:
        candidate = matches[-1].strip().strip("`\"'*.")
    else:
        # Fall back to last non-empty line
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        candidate = lines[-1].strip("`\"'*.") if lines else text

    if task.answer_type == "yes_no":
        low = candidate.lower()
        if "yes" in low and "no" not in low:
            return "Yes"
        if "no" in low and "yes" not in low:
            return "No"
        if low.startswith("yes"):
            return "Yes"
        if low.startswith("no"):
            return "No"
        return candidate

    if task.answer_type in {"integer", "number"}:
        # Remove currency symbols/commas and extract first number
        cleaned = candidate.replace(",", "")
        num_match = re.search(r"-?\d+(?:\.\d+)?", cleaned)
        if num_match:
            val_str = num_match.group(0)
            if task.answer_type == "integer":
                try:
                    return str(int(round(float(val_str))))
                except ValueError:
                    return val_str
            return val_str
        return candidate

    if task.answer_type == "choice" and task.choices:
        cand_low = candidate.lower()
        # Exact match first
        for c in task.choices:
            if cand_low == c.lower():
                return c
        # Substring match (longest choice first to avoid prefix collisions)
        for c in sorted(task.choices, key=len, reverse=True):
            if c.lower() in cand_low:
                return c
    return candidate


class VLMAdapter(ABC):
    """Abstract interface for evaluating any Vision-Language Model."""

    model_name: str = ""

    @abstractmethod
    def predict(self, task: VisualTask) -> ModelPrediction:
        """Send one visual task to the model and return a structured prediction."""
