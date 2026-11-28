"""Industry-grade metrics aggregation: 95% Wilson CI, cost Pareto, robustness drop, and baseline diff."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Sequence

from src.schema import GradeResult


def wilson_ci_95(correct: int, total: int) -> tuple[float, float]:
    """Compute 95% Wilson score confidence interval (returned as percentages 0..100)."""
    if total == 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = correct / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return (round(max(0.0, center - margin) * 100.0, 1), round(min(1.0, center + margin) * 100.0, 1))


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(s[int(k)], 1)
    return round(s[f] * (c - k) + s[c] * (k - f), 1)


def _acc(items: Sequence[GradeResult]) -> dict[str, Any]:
    total = len(items)
    correct = sum(1 for g in items if g.is_correct)
    lats = [g.latency_ms for g in items]
    ci_low, ci_high = wilson_ci_95(correct, total)
    total_cost = round(sum(g.estimated_cost_usd for g in items), 6)
    cost_per_1k = round((total_cost / total) * 1000.0, 4) if total else 0.0
    cost_per_correct = round(total_cost / correct, 6) if correct else None
    return {
        "total": total,
        "correct": correct,
        "accuracy": round((correct / total) * 100.0, 1) if total else 0.0,
        "ci_95_low": ci_low,
        "ci_95_high": ci_high,
        "avg_latency_ms": round(sum(lats) / total, 1) if total else 0.0,
        "p50_latency_ms": _percentile(lats, 50.0),
        "p95_latency_ms": _percentile(lats, 95.0),
        "total_tokens": sum(g.prompt_tokens + g.completion_tokens for g in items),
        "total_cost_usd": total_cost,
        "cost_per_1k_tasks_usd": cost_per_1k,
        "cost_per_correct_usd": cost_per_correct,
        "cache_hits": sum(1 for g in items if g.cached),
    }


def compare_against_baseline(grades: Sequence[GradeResult], baseline_grades_path: Path) -> dict[str, Any]:
    """Compare current grades against a saved baseline grades.jsonl to detect regressions."""
    baseline_map: dict[tuple[str, str], dict[str, Any]] = {}
    with baseline_grades_path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                baseline_map[(row["model_name"], row["task_id"])] = row

    matched = 0
    regressions: list[dict[str, str]] = []
    improvements: list[dict[str, str]] = []
    base_correct = 0
    curr_correct = 0

    for g in grades:
        prev = baseline_map.get((g.model_name, g.task_id))
        if not prev:
            continue
        matched += 1
        prev_ok = bool(prev["is_correct"])
        base_correct += int(prev_ok)
        curr_correct += int(g.is_correct)
        if prev_ok and not g.is_correct:
            regressions.append(
                {
                    "model": g.model_name,
                    "task_id": g.task_id,
                    "failure_mode": g.failure_mode,
                    "prev": str(prev["parsed_answer"]),
                    "curr": g.parsed_answer,
                }
            )
        elif not prev_ok and g.is_correct:
            improvements.append(
                {
                    "model": g.model_name,
                    "task_id": g.task_id,
                    "prev": str(prev["parsed_answer"]),
                    "curr": g.parsed_answer,
                }
            )

    base_acc = round((base_correct / matched) * 100.0, 1) if matched else 0.0
    curr_acc = round((curr_correct / matched) * 100.0, 1) if matched else 0.0
    return {
        "baseline_path": str(baseline_grades_path),
        "matched_pairs": matched,
        "baseline_accuracy": base_acc,
        "current_accuracy": curr_acc,
        "delta_accuracy": round(curr_acc - base_acc, 1),
        "regressions_count": len(regressions),
        "improvements_count": len(improvements),
        "regressions": regressions[:20],
        "improvements": improvements[:20],
    }


def analyze_results(
    grades: Sequence[GradeResult],
    baseline_path: Path | None = None,
) -> dict[str, Any]:
    """Compute per-model, per-domain, per-difficulty, perturbation robustness, and executive findings."""
    by_model: dict[str, list[GradeResult]] = defaultdict(list)
    for g in grades:
        by_model[g.model_name].append(g)

    models_summary: dict[str, Any] = {}
    for model_name, m_grades in by_model.items():
        by_domain: dict[str, list[GradeResult]] = defaultdict(list)
        by_diff: dict[str, list[GradeResult]] = defaultdict(list)
        by_skill: dict[str, list[GradeResult]] = defaultdict(list)
        by_perturb: dict[str, list[GradeResult]] = defaultdict(list)
        fail_counts = Counter()

        for g in m_grades:
            by_domain[g.domain].append(g)
            by_diff[g.difficulty].append(g)
            by_skill[g.reasoning_skill].append(g)
            by_perturb[g.perturbation].append(g)
            if not g.is_correct:
                fail_counts[g.failure_mode] += 1

        perturb_stats = {p: _acc(v) for p, v in sorted(by_perturb.items())}
        robustness_drop: dict[str, float] = {}
        if "clean" in perturb_stats:
            clean_acc = perturb_stats["clean"]["accuracy"]
            for p, st in perturb_stats.items():
                if p != "clean":
                    robustness_drop[p] = round(st["accuracy"] - clean_acc, 1)

        models_summary[model_name] = {
            "overall": _acc(m_grades),
            "by_domain": {d: _acc(v) for d, v in sorted(by_domain.items())},
            "by_difficulty": {k: _acc(by_diff[k]) for k in ["easy", "medium", "hard"] if k in by_diff},
            "by_skill": {s: _acc(v) for s, v in sorted(by_skill.items())},
            "by_perturbation": perturb_stats,
            "robustness_drop": robustness_drop,
            "failure_modes": dict(fail_counts.most_common()),
        }

    global_failures = Counter(g.failure_mode for g in grades if not g.is_correct)
    findings = _generate_executive_findings(models_summary, global_failures)
    baseline_diff = compare_against_baseline(grades, baseline_path) if (baseline_path and baseline_path.exists()) else None

    return {
        "total_evaluations": len(grades),
        "models": models_summary,
        "global_failure_modes": dict(global_failures.most_common()),
        "executive_findings": findings,
        "baseline_diff": baseline_diff,
    }


def _generate_executive_findings(models_summary: dict[str, Any], global_failures: Counter) -> list[str]:
    if not models_summary:
        return ["No model evaluations were executed in this run."]
    findings: list[str] = []
    ranked = sorted(models_summary.items(), key=lambda kv: kv[1]["overall"]["accuracy"], reverse=True)
    top_name, top_stats = ranked[0]
    ov = top_stats["overall"]
    findings.append(
        f"Top model: '{top_name}' achieved {ov['accuracy']}% accuracy (95% CI: {ov['ci_95_low']}%–{ov['ci_95_high']}%) "
        f"at an estimated ${ov['cost_per_1k_tasks_usd']:.2f} per 1,000 tasks (p50 latency {ov['p50_latency_ms']} ms)."
    )
    if len(ranked) >= 2:
        low_name, low_stats = ranked[-1]
        gap = round(ov["accuracy"] - low_stats["overall"]["accuracy"], 1)
        findings.append(
            f"Benchmark discriminates cleanly between models: +{gap} percentage points separating '{top_name}' over '{low_name}'."
        )
    # Hardest domain overall
    domain_scores: dict[str, list[float]] = defaultdict(list)
    for _, st in models_summary.items():
        for d, dst in st["by_domain"].items():
            domain_scores[d].append(dst["accuracy"])
    if domain_scores:
        hardest = min(domain_scores.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
        avg_h = round(sum(hardest[1]) / len(hardest[1]), 1)
        findings.append(f"Most challenging visual domain: '{hardest[0]}' (mean accuracy {avg_h}% across evaluated models).")
    if global_failures:
        top_fm, top_cnt = global_failures.most_common(1)[0]
        findings.append(f"Dominant failure mode: '{top_fm}' accounted for {top_cnt} errors.")
    # Robustness note if perturbations ran
    drops = [
        (m, p, d)
        for m, st in models_summary.items()
        for p, d in st.get("robustness_drop", {}).items()
    ]
    if drops:
        worst_m, worst_p, worst_d = min(drops, key=lambda x: x[2])
        findings.append(
            f"Real-world robustness impact: '{worst_m}' accuracy shifted by {worst_d:+.1f} pts under '{worst_p}' degradation."
        )
    return findings
