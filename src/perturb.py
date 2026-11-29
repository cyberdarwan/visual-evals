"""Deterministic real-world image perturbation engine for VLM robustness stress testing."""

from __future__ import annotations

import hashlib
import io
import random
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SUPPORTED_PERTURBATIONS = ("clean", "compressed", "scan_noise", "phone_photo", "blind")


def _seeded_rng(task_id: str, perturbation: str) -> random.Random:
    digest = int(hashlib.sha256(f"{task_id}:{perturbation}".encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(digest)


def _find_perspective_coeffs(src_pts: list[tuple[float, float]], dst_pts: list[tuple[float, float]]) -> list[float]:
    """Solve 8-DOF homography coefficients for PIL Image.transform(PERSPECTIVE)."""
    matrix = []
    for p1, p2 in zip(dst_pts, src_pts):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(matrix, dtype=np.float64)
    B = np.array(src_pts, dtype=np.float64).reshape(8)
    return np.linalg.solve(A, B).tolist()


def apply_perturbation(src_path: Path, dst_path: Path, perturbation: str, task_id: str) -> Path:
    """Apply a realistic, deterministic visual degradation to a clean PNG."""
    if perturbation == "clean":
        return src_path
    if perturbation not in SUPPORTED_PERTURBATIONS:
        raise ValueError(f"Unknown perturbation '{perturbation}'. Supported: {SUPPORTED_PERTURBATIONS}")

    rng = _seeded_rng(task_id, perturbation)
    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
    w, h = rgb.size

    if perturbation == "blind":
        # Blind / Text-Only Control: strips all visual evidence to verify zero language-shortcut leakage
        blank = Image.new("RGB", (w, h), "#F8FAFC")
        draw = ImageDraw.Draw(blank)
        for bx in range(40, w - 40, 120):
            draw.line([bx, 40, bx, h - 40], fill="#E2E8F0", width=1)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        except OSError:
            font = ImageFont.load_default()
        draw.text((w // 2 - 220, h // 2 - 16), "[IMAGE WITHHELD — BLIND CONTROL]", fill="#64748B", font=font)
        blank.save(dst_path, format="PNG")
        return dst_path

    if perturbation == "compressed":
        small = rgb.resize((int(w * 0.72), int(h * 0.72)), Image.Resampling.BILINEAR)
        buf = io.BytesIO()
        small.save(buf, format="JPEG", quality=24, subsampling=2)
        buf.seek(0)
        degraded = Image.open(buf).convert("RGB").resize((w, h), Image.Resampling.BILINEAR)
        degraded.save(dst_path, format="PNG")
        return dst_path

    if perturbation == "phone_photo":
        # Simulate snapping a handheld smartphone photo of a monitor/sheet:
        # 3D perspective trapezoid warp + uneven ambient vignette lighting + mild lens softness
        dx = w * rng.uniform(0.025, 0.045)
        dy = h * rng.uniform(0.020, 0.038)
        src_pts = [(0.0, 0.0), (float(w), 0.0), (float(w), float(h)), (0.0, float(h))]
        if rng.random() < 0.5:
            dst_pts = [(dx, dy), (w - dx * 0.4, dy * 0.3), (w - dx * 0.2, h - dy * 0.5), (dx * 0.3, h - dy * 0.2)]
        else:
            dst_pts = [(dx * 0.4, dy * 0.3), (w - dx, dy), (w - dx * 0.3, h - dy * 0.2), (dx * 0.2, h - dy * 0.5)]
        coeffs = _find_perspective_coeffs(src_pts, dst_pts)
        warped = rgb.transform((w, h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC, fillcolor=(28, 32, 38))
        soft = warped.filter(ImageFilter.GaussianBlur(radius=0.55))

        # Uneven lighting gradient (overhead glare on one corner + soft vignette)
        arr = np.asarray(soft, dtype=np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx_grid = (xx / w) - 0.5
        ny_grid = (yy / h) - 0.5
        vignette = 1.0 - 0.24 * (nx_grid**2 + ny_grid**2) * 2.2
        glare = 18.0 * np.exp(-(((xx / w - 0.25) ** 2 + (yy / h - 0.2) ** 2) / 0.14))
        lit = np.clip(arr * vignette[:, :, None] + glare[:, :, None], 0, 255).astype(np.uint8)
        Image.fromarray(lit, mode="RGB").save(dst_path, format="PNG")
        return dst_path

    # scan_noise: scanned document realism (slight tilt, mild blur, lower contrast, watermark, light grain)
    angle = rng.choice([-2.1, -1.6, 1.6, 2.1])
    bg_color = rgb.getpixel((4, 4))
    tilted = rgb.rotate(angle, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=bg_color)
    blurred = tilted.filter(ImageFilter.GaussianBlur(radius=0.65))
    low_contrast = ImageEnhance.Contrast(blurred).enhance(0.84)

    overlay = Image.new("RGBA", low_contrast.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    except OSError:
        font = ImageFont.load_default()
    draw.text((w // 6, h // 2 - 25), "INTERNAL SCAN COPY", fill=(120, 130, 145, 58), font=font)
    watermarked = Image.alpha_composite(low_contrast.convert("RGBA"), overlay).convert("RGB")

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
