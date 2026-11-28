"""Deterministic real-world image perturbation engine for VLM robustness stress testing."""

from __future__ import annotations

import hashlib
import io
import random
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SUPPORTED_PERTURBATIONS = ("clean", "compressed", "scan_noise")


def _seeded_rng(task_id: str, perturbation: str) -> random.Random:
    digest = int(hashlib.sha256(f"{task_id}:{perturbation}".encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(digest)


def apply_perturbation(src_path: Path, dst_path: Path, perturbation: str, task_id: str) -> Path:
    """Apply a realistic, deterministic visual degradation to a clean PNG."""
    if perturbation == "clean":
        return src_path
    if perturbation not in SUPPORTED_PERTURBATIONS:
        raise ValueError(f"Unknown perturbation '{perturbation}'. Supported: {SUPPORTED_PERTURBATIONS}")

    rng = _seeded_rng(task_id, perturbation)
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")

    if perturbation == "compressed":
        # Simulate messaging-app / Slack screenshot compression (downscale + aggressive JPEG + upscale)
        w, h = rgb.size
        small = rgb.resize((int(w * 0.72), int(h * 0.72)), Image.Resampling.BILINEAR)
        buf = io.BytesIO()
        small.save(buf, format="JPEG", quality=24, subsampling=2)
        buf.seek(0)
        degraded = Image.open(buf).convert("RGB").resize((w, h), Image.Resampling.BILINEAR)
        degraded.save(dst_path, format="PNG")
        return dst_path

    # scan_noise: phone-photo / scanned document realism (slight tilt, mild blur, lower contrast, watermark, light grain)
    angle = rng.choice([-2.1, -1.6, 1.6, 2.1])
    bg_color = rgb.getpixel((4, 4))
    tilted = rgb.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=bg_color)
    blurred = tilted.filter(ImageFilter.GaussianBlur(radius=0.65))
    low_contrast = ImageEnhance.Contrast(blurred).enhance(0.84)

    # Subtle diagonal watermark
    overlay = Image.new("RGBA", low_contrast.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
    w, h = low_contrast.size
    draw.text((w // 6, h // 2 - 25), "INTERNAL SCAN COPY", fill=(120, 130, 145, 58), font=font)
    watermarked = Image.alpha_composite(low_contrast.convert("RGBA"), overlay).convert("RGB")

    # Mild deterministic sensor grain
    arr = np.asarray(watermarked, dtype=np.int16)
    np_rng = np.random.default_rng(rng.randint(1, 2**31 - 1))
    noise = np_rng.normal(0.0, 5.5, size=arr.shape).astype(np.int16)
    noisy = np.clip(arr + noise, 0, 255).astype(np.uint8)
    Image.fromarray(noisy, mode="RGB").save(dst_path, format="PNG")
    return dst_path


def expand_with_perturbations(
    clean_tasks: Sequence["VisualTask"],
    perturbations: Sequence[str],
    images_dir: Path,
) -> list["VisualTask"]:
    """Expand clean tasks into requested perturbation variants while preserving exact ground truth."""
    from src.schema import VisualTask

    expanded: list[VisualTask] = []
    for p in perturbations:
        if p not in SUPPORTED_PERTURBATIONS:
            raise ValueError(f"Unsupported perturbation '{p}'. Choose from: {SUPPORTED_PERTURBATIONS}")

    for task in clean_tasks:
        for p in perturbations:
            if p == "clean":
                expanded.append(task)
            else:
                new_id = f"{task.task_id}__{p}"
                dst = images_dir / f"{new_id}.png"
                apply_perturbation(Path(task.image_path), dst, p, task.task_id)
                data = task.to_dict()
                data["task_id"] = new_id
                data["base_task_id"] = task.task_id
                data["perturbation"] = p
                data["image_path"] = str(dst)
                expanded.append(VisualTask.from_dict(data))
    return expanded
