"""Automated quality and sanity gates for generated visual tasks."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image

from src.schema import SanityCheckResult, VisualTask


def check_task_sanity(task: VisualTask) -> SanityCheckResult:
    """Validate image integrity, visual richness, and ground-truth schema."""
    checks: dict[str, bool] = {}
    errors: list[str] = []
    width = 0
    height = 0
    pixel_std = 0.0

    image_file = Path(task.image_path)
    checks["file_exists"] = image_file.exists() and image_file.stat().st_size > 1024
    if not checks["file_exists"]:
        errors.append(f"Image file missing or too small: {task.image_path}")

    if checks["file_exists"]:
        try:
            with Image.open(image_file) as img:
                img.load()
                rgb = img.convert("RGB")
                width, height = rgb.size
                arr = np.asarray(rgb, dtype=np.float32)
                pixel_std = float(arr.std())
                unique_sample = len(np.unique(arr[::4, ::4].reshape(-1, 3), axis=0))
            checks["image_decodes"] = True
            checks["valid_resolution"] = width >= 600 and height >= 400
            is_blind = task.perturbation == "blind"
            checks["non_blank_variance"] = True if is_blind else (pixel_std >= 8.0)
            checks["color_diversity"] = True if is_blind else (unique_sample >= 6)
            if not checks["valid_resolution"]:
                errors.append(f"Resolution too small: {width}x{height}")
            if not checks["non_blank_variance"]:
                errors.append(f"Image appears blank or near-constant (std={pixel_std:.2f})")
            if not checks["color_diversity"]:
                errors.append(f"Low color diversity ({unique_sample} unique sampled colors)")
        except Exception as exc:  # pragma: no cover - defensive
            checks["image_decodes"] = False
            checks["valid_resolution"] = False
            checks["non_blank_variance"] = False
            checks["color_diversity"] = False
            errors.append(f"Image decode failed: {exc}")
    else:
        checks["image_decodes"] = False
        checks["valid_resolution"] = False
        checks["non_blank_variance"] = False
        checks["color_diversity"] = False

    checks["question_non_empty"] = bool(task.question and len(task.question.strip()) >= 12)
    if not checks["question_non_empty"]:
        errors.append("Question text is missing or too short.")

    checks["ground_truth_non_empty"] = bool(str(task.ground_truth).strip())
    if not checks["ground_truth_non_empty"]:
        errors.append("Ground truth is empty.")

    checks["answer_type_valid"] = _validate_answer_type(task)
    if not checks["answer_type_valid"]:
        errors.append(
            f"Ground truth '{task.ground_truth}' does not match answer_type '{task.answer_type}'"
        )

    checks["scene_graph_present"] = bool(task.scene_graph)
    if not checks["scene_graph_present"]:
        errors.append("Scene graph metadata is empty.")

    passed = all(checks.values())
    return SanityCheckResult(
        task_id=task.task_id,
        passed=passed,
        checks=checks,
        errors=errors,
        image_width=width,
        image_height=height,
        pixel_std=round(pixel_std, 2),
    )


def _validate_answer_type(task: VisualTask) -> bool:
    gt = str(task.ground_truth).strip()
    if task.answer_type == "integer":
        try:
            int(gt)
            return True
        except ValueError:
            return False
    if task.answer_type == "number":
        try:
            float(gt)
            return True
        except ValueError:
            return False
    if task.answer_type == "yes_no":
        return gt.lower() in {"yes", "no"}
    if task.answer_type == "choice":
        return bool(task.choices) and gt in task.choices
    return len(gt) > 0


def run_sanity_suite(tasks: Iterable[VisualTask]) -> tuple[list[SanityCheckResult], dict[str, int]]:
    """Run sanity checks over a batch of tasks and return summary stats."""
    results = [check_task_sanity(t) for t in tasks]
    passed = sum(1 for r in results if r.passed)
    failed = len(results) - passed
    return results, {"total": len(results), "passed": passed, "failed": failed}
