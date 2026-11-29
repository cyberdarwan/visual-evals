#!/usr/bin/env python3
"""Visual Task Factory — Industry-Grade VLM Benchmark Generator & Evaluation Harness.

Examples:
  # 1. Zero-config default (24 clean tasks across 4 domains x 3 tiers, offline mock models)
  python run_factory.py

  # 2. Run a version-controlled YAML benchmark suite
  python run_factory.py --config configs/enterprise_benchmark.yaml

  # 3. Live Gemini evaluation with disk response caching & real-world stress perturbations
  python run_factory.py --seed 42 --perturb clean scan_noise --cache --models gemini:gemini-2.5-flash gemini:gemini-2.5-flash-lite

  # 4. CI regression gate comparing against a saved baseline
  python run_factory.py --seed 42 --compare-baseline runs/seed_42/grades.jsonl --min-accuracy 60
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Sequence

import yaml
from dotenv import load_dotenv

from src.analyzer import analyze_results
from src.cache import PredictionCache
from src.domains import get_domain, list_domains
from src.evaluator import evaluate_models
from src.models import load_model_adapter
from src.oracle import run_oracle_audit
from src.perturb import SUPPORTED_PERTURBATIONS, expand_with_perturbations
from src.reporter import save_run_artifacts
from src.sanity import run_sanity_suite
from src.schema import Difficulty, VisualTask

ALL_DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")


def generate_benchmark_suite(
    seed: int,
    domains: Sequence[str],
    difficulties: Sequence[Difficulty],
    tasks_per_difficulty: int,
    images_dir: Path,
) -> list[VisualTask]:
    """Deterministically generate visual tasks across requested domains and difficulty tiers."""
    tasks: list[VisualTask] = []
    for domain_name in domains:
        generator = get_domain(domain_name)
        for difficulty in difficulties:
            for idx in range(tasks_per_difficulty):
                task = generator.generate(
                    seed=seed,
                    difficulty=difficulty,
                    output_dir=images_dir,
                    task_index=idx,
                )
                tasks.append(task)
    return tasks


def load_yaml_config(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Visual Task Factory — Automated Multimodal Benchmark Generator & VLM Evaluator"
    )
    parser.add_argument("--config", type=Path, default=None, help="Optional YAML benchmark config file")
    parser.add_argument("--seed", type=int, default=None, help="Deterministic random seed (default: 42)")
    parser.add_argument("--domains", nargs="+", default=None, choices=list_domains(), help="Visual domains to generate")
    parser.add_argument("--difficulties", nargs="+", default=None, choices=list(ALL_DIFFICULTIES), help="Difficulty tiers")
    parser.add_argument("--tasks-per-difficulty", type=int, default=None, help="Tasks per (domain, difficulty) slot")
    parser.add_argument(
        "--perturb",
        nargs="+",
        default=None,
        choices=list(SUPPORTED_PERTURBATIONS),
        help="Image perturbation modes: clean, compressed, scan_noise (default: clean)",
    )
    parser.add_argument("--models", nargs="+", default=None, help="Models to evaluate (e.g. mock-strong or gemini:gemini-2.5-flash)")
    parser.add_argument("--max-tokens", type=int, default=None, help="Standardized output token cap per model call (default: 4096)")
    parser.add_argument("--adversarial", action="store_true", help="Append UNANSWERABLE hallucination probes & Causal Counterfactual Twin Pairs")
    parser.add_argument("--delay", type=float, default=None, help="Polite delay in seconds between live API calls")
    parser.add_argument("--cache", action="store_true", help="Enable SHA-256 disk response caching for resumable $0 re-runs")
    parser.add_argument("--cache-path", type=Path, default=Path("cache/predictions_cache.json"), help="Disk cache JSON path")
    parser.add_argument("--compare-baseline", type=Path, default=None, help="Path to baseline grades.jsonl for regression diff")
    parser.add_argument("--min-accuracy", type=float, default=None, help="CI gate: fail with exit code 2 if top model accuracy < threshold")
    parser.add_argument("--output-dir", type=Path, default=None, help="Output directory (default: runs/seed_<seed>)")
    parser.add_argument("--generate-only", action="store_true", help="Generate tasks & verify sanity/oracle gates without calling VLMs")
    args = parser.parse_args()

    cfg = load_yaml_config(args.config) if args.config else {}

    args.seed = args.seed if args.seed is not None else int(cfg.get("seed", 42))
    args.domains = args.domains if args.domains is not None else list(cfg.get("domains", list_domains()))
    args.difficulties = args.difficulties if args.difficulties is not None else list(cfg.get("difficulties", ALL_DIFFICULTIES))
    args.tasks_per_difficulty = args.tasks_per_difficulty if args.tasks_per_difficulty is not None else int(cfg.get("tasks_per_difficulty", 2))
    args.perturb = args.perturb if args.perturb is not None else list(cfg.get("perturbations", ["clean"]))
    args.models = args.models if args.models is not None else list(cfg.get("models", ["mock-strong", "mock-weak"]))
    args.max_tokens = args.max_tokens if args.max_tokens is not None else int(cfg.get("max_tokens", 4096))
    args.adversarial = bool(args.adversarial or cfg.get("adversarial", False))
    args.delay = args.delay if args.delay is not None else float(cfg.get("delay", 2.0))
    args.cache = bool(args.cache or cfg.get("use_cache", False))
    return args


def main() -> None:
    load_dotenv()
    args = parse_args()
    out_dir: Path = args.output_dir or Path("runs") / f"seed_{args.seed}"
    images_dir = out_dir / "images"

    print(
        f"=== Visual Task Factory | seed={args.seed} | domains={args.domains} | "
        f"difficulties={args.difficulties} | perturb={args.perturb} | max_tokens={args.max_tokens} | adversarial={args.adversarial} ==="
    )
    clean_tasks = generate_benchmark_suite(
        seed=args.seed,
        domains=args.domains,
        difficulties=args.difficulties,
        tasks_per_difficulty=args.tasks_per_difficulty,
        images_dir=images_dir,
    )
    if args.adversarial:
        from src.adversarial import (
            generate_counterfactual_pairs,
            generate_prompt_injection_probes,
            generate_unanswerable_probes,
        )

        clean_tasks.extend(generate_unanswerable_probes(args.seed, images_dir))
        clean_tasks.extend(generate_counterfactual_pairs(args.seed, images_dir))
        clean_tasks.extend(generate_prompt_injection_probes(args.seed, images_dir))

    tasks = expand_with_perturbations(clean_tasks, args.perturb, images_dir)
    print(f"Prepared {len(tasks)} visual tasks ({len(clean_tasks)} base x {len(args.perturb)} perturbation modes)")

    sanity_results, sanity_summary = run_sanity_suite(tasks)
    print(f"Sanity Gates: {sanity_summary['passed']}/{sanity_summary['total']} passed")
    if sanity_summary["failed"] > 0:
        for res in sanity_results:
            if not res.passed:
                print(f"  [SANITY FAIL] {res.task_id}: {res.errors}")
        raise SystemExit(1)

    oracle_summary, oracle_errors = run_oracle_audit(tasks)
    print(f"Oracle GT Audit: {oracle_summary['passed']}/{oracle_summary['total']} verified")
    if oracle_summary["failed"] > 0:
        for err in oracle_errors:
            print(f"  [ORACLE FAIL] {err}")
        raise SystemExit(1)

    if args.generate_only:
        analysis = analyze_results([])
        paths = save_run_artifacts(out_dir, args.seed, tasks, sanity_results, sanity_summary, oracle_summary, [], [], analysis)
        print(f"Saved generation artifacts to {out_dir} (HTML gallery: {paths['html']})")
        return

    cache = PredictionCache(args.cache_path) if args.cache else None
    adapters = [load_model_adapter(m, delay_seconds=args.delay, max_tokens=args.max_tokens) for m in args.models]
    predictions, grades = evaluate_models(
        tasks, adapters, cache=cache, checkpoint_path=out_dir / "grades_checkpoint.jsonl", verbose=True
    )
    analysis = analyze_results(grades, baseline_path=args.compare_baseline)
    paths = save_run_artifacts(
        out_dir, args.seed, tasks, sanity_results, sanity_summary, oracle_summary, predictions, grades, analysis
    )

    print("\n=== Executive Leaderboard ===")
    for model_name, stats in analysis["models"].items():
        ov = stats["overall"]
        print(
            f"  {model_name:30s} | {ov['accuracy']:5.1f}% (95% CI {ov['ci_95_low']:4.1f}-{ov['ci_95_high']:5.1f}%) "
            f"| p50 {ov['p50_latency_ms']:5.1f}ms | ${ov['cost_per_1k_tasks_usd']:.2f}/1K"
        )

    print("\n=== Executive Findings ===")
    for finding in analysis.get("executive_findings", []):
        print(f"  - {finding}")

    print(f"\nArtifacts saved:")
    print(f"  - Executive Markdown: {paths['markdown']}")
    print(f"  - Interactive HTML:   {paths['html']}")
    print(f"  - JSONL Traces:       {paths['grades']}")

    if args.min_accuracy is not None and analysis["models"]:
        top_acc = max(s["overall"]["accuracy"] for s in analysis["models"].values())
        if top_acc < args.min_accuracy:
            print(f"\n[CI GATE FAILED] Top model accuracy {top_acc}% < required threshold {args.min_accuracy}%")
            raise SystemExit(2)
        print(f"\n[CI GATE PASSED] Top model accuracy {top_acc}% >= threshold {args.min_accuracy}%")


if __name__ == "__main__":
    main()
