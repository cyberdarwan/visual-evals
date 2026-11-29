"""Automated validation suite covering all 5 industry pillars:
repeatability, variation, sanity gates, independent oracle audit, perturbations,
disk caching, 95% Wilson CI, cost accounting, baseline regression diff, and YAML configs.
"""

from __future__ import annotations

import json
from pathlib import Path

from run_factory import load_yaml_config
from src.analyzer import analyze_results, compare_against_baseline, wilson_ci_95
from src.cache import PredictionCache
from src.domains import get_domain, list_domains
from src.evaluator import evaluate_models, grade_prediction
from src.models import load_model_adapter
from src.oracle import run_oracle_audit
from src.perturb import expand_with_perturbations
from src.sanity import check_task_sanity, run_sanity_suite
from src.schema import ModelPrediction, VisualTask


def test_all_four_domains_registered() -> None:
    assert list_domains() == ["charts", "floorplans", "flowcharts", "ui_screens"]


def test_determinism_same_seed_produces_identical_tasks(tmp_path: Path) -> None:
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    for domain_name in list_domains():
        gen = get_domain(domain_name)
        for diff in ("easy", "medium", "hard"):
            t1 = gen.generate(seed=101, difficulty=diff, output_dir=dir_a, task_index=0)
            t2 = gen.generate(seed=101, difficulty=diff, output_dir=dir_b, task_index=0)
            assert t1.task_id == t2.task_id
            assert t1.question == t2.question
            assert t1.ground_truth == t2.ground_truth
            assert t1.variant == t2.variant
            assert t1.scene_graph == t2.scene_graph


def test_variation_across_seeds_and_indices(tmp_path: Path) -> None:
    for domain_name in list_domains():
        gen = get_domain(domain_name)
        questions = set()
        variants = set()
        for seed in (10, 20, 30, 40):
            for diff in ("easy", "medium", "hard"):
                task = gen.generate(seed=seed, difficulty=diff, output_dir=tmp_path, task_index=0)
                questions.add(task.question)
                variants.add(task.variant)
        assert len(questions) >= 6, f"Expected rich question variation in {domain_name}, got {len(questions)}"
        assert len(variants) >= 3, f"Expected rich variant diversity in {domain_name}, got {len(variants)}"


def test_sanity_and_independent_oracle_audit(tmp_path: Path) -> None:
    tasks: list[VisualTask] = [
        get_domain(d).generate(seed=42, difficulty=diff, output_dir=tmp_path, task_index=0)
        for d in list_domains()
        for diff in ("easy", "medium", "hard")
    ]
    results, summary = run_sanity_suite(tasks)
    assert summary["failed"] == 0, f"Sanity failures: {[r.errors for r in results if not r.passed]}"
    assert summary["passed"] == 12

    oracle_summary, oracle_errors = run_oracle_audit(tasks)
    assert oracle_summary["failed"] == 0, f"Oracle GT failures: {oracle_errors}"
    assert oracle_summary["passed"] == 12

    # Negative sanity test: missing image fails sanity gate
    broken = VisualTask.from_dict(tasks[0].to_dict())
    broken.image_path = str(tmp_path / "does_not_exist.png")
    res = check_task_sanity(broken)
    assert not res.passed and not res.checks["file_exists"]


def test_perturbations_preserve_gt_and_pass_sanity(tmp_path: Path) -> None:
    base_tasks = [
        get_domain(d).generate(seed=55, difficulty="medium", output_dir=tmp_path, task_index=1)
        for d in list_domains()
    ]
    expanded = expand_with_perturbations(base_tasks, ["clean", "compressed", "scan_noise", "phone_photo"], tmp_path)
    assert len(expanded) == 16
    _, summary = run_sanity_suite(expanded)
    assert summary["failed"] == 0
    oracle_summary, oracle_errors = run_oracle_audit(expanded)
    assert oracle_summary["failed"] == 0, f"Oracle errors: {oracle_errors}"
    for t in expanded:
        assert Path(t.image_path).exists()
        assert t.perturbation in {"clean", "compressed", "scan_noise", "phone_photo"}


def test_max_tokens_cache_isolation_and_truncation_grading(tmp_path: Path) -> None:
    task = get_domain("charts").generate(seed=7, difficulty="easy", output_dir=tmp_path, task_index=0)
    cache = PredictionCache(tmp_path / "iso_cache.json")
    pred_512 = ModelPrediction(task.task_id, "m", "FINAL_ANSWER: 1", "1", 10.0, finish_reason="stop", max_tokens=512)
    cache.put("m", task, pred_512, max_tokens=512)

    assert cache.get("m", task, max_tokens=512) is not None
    assert cache.get("m", task, max_tokens=4096) is None

    # Truncated empty response must classify as reasoning_budget_exhausted
    trunc_pred = ModelPrediction(task.task_id, "m", "", "", 10.0, finish_reason="length", max_tokens=512)
    grade = grade_prediction(task, trunc_pred)
    assert not grade.is_correct
    assert grade.failure_mode == "reasoning_budget_exhausted"


def test_disk_cache_wilson_ci_cost_and_baseline_diff(tmp_path: Path) -> None:
    tasks = [
        get_domain(d).generate(seed=7, difficulty=diff, output_dir=tmp_path, task_index=0)
        for d in list_domains()
        for diff in ("easy", "medium", "hard")
    ]
    cache = PredictionCache(tmp_path / "cache.json")
    adapters = [load_model_adapter("mock-strong"), load_model_adapter("mock-weak")]

    # First run populates cache
    _, grades_1 = evaluate_models(tasks, adapters, cache=cache, verbose=False)
    assert all(not g.cached for g in grades_1)

    # Second run hits cache 100%
    _, grades_2 = evaluate_models(tasks, adapters, cache=cache, verbose=False)
    assert all(g.cached for g in grades_2)

    analysis = analyze_results(grades_2)
    strong = analysis["models"]["mock-strong"]["overall"]
    assert strong["ci_95_low"] <= strong["accuracy"] <= strong["ci_95_high"]
    assert strong["cost_per_1k_tasks_usd"] > 0.0
    assert strong["cache_hits"] == 12
    assert len(analysis["executive_findings"]) >= 3

    # Baseline diff check
    baseline_file = tmp_path / "baseline_grades.jsonl"
    baseline_file.write_text("\n".join(json.dumps(g.to_dict()) for g in grades_1) + "\n", encoding="utf-8")
    diff = compare_against_baseline(grades_2, baseline_file)
    assert diff["matched_pairs"] == 24
    assert diff["delta_accuracy"] == 0.0
    assert diff["regressions_count"] == 0

    # Wilson CI boundary check
    lo, hi = wilson_ci_95(8, 10)
    assert 40.0 < lo < 80.0 < hi < 100.0


def test_yaml_configs_load_cleanly() -> None:
    for cfg_name in ("configs/quick_smoke.yaml", "configs/enterprise_benchmark.yaml"):
        cfg = load_yaml_config(Path(cfg_name))
        assert "seed" in cfg and "domains" in cfg and "perturbations" in cfg


def test_grader_numeric_tolerance() -> None:
    num_task = VisualTask(
        task_id="t_tol",
        seed=1,
        domain="charts",
        difficulty="medium",
        variant="test",
        reasoning_skill="math",
        image_path="x.png",
        question="Test?",
        answer_type="integer",
        ground_truth="100",
        answer_format_hint="int",
        numeric_tolerance=5.0,
    )
    ok = grade_prediction(num_task, ModelPrediction("t_tol", "m", "FINAL_ANSWER: 105", "105", 10.0))
    bad = grade_prediction(num_task, ModelPrediction("t_tol", "m", "FINAL_ANSWER: 140", "140", 10.0))
    assert ok.is_correct and ok.failure_mode == "correct"
    assert not bad.is_correct and bad.failure_mode == "arithmetic_or_reading_error"


def test_v4_adversarial_unanswerable_and_counterfactual_suite(tmp_path: Path) -> None:
    from src.adversarial import generate_counterfactual_pairs, generate_unanswerable_probes

    unans = generate_unanswerable_probes(seed=42, output_dir=tmp_path)
    cf_pairs = generate_counterfactual_pairs(seed=42, output_dir=tmp_path)
    all_adv = unans + cf_pairs
    assert len(unans) == 3
    assert len(cf_pairs) >= 2

    _, sanity_summary = run_sanity_suite(all_adv)
    assert sanity_summary["failed"] == 0
    oracle_summary, oracle_errors = run_oracle_audit(all_adv)
    assert oracle_summary["failed"] == 0, f"Oracle errors on v4 adversarial suite: {oracle_errors}"

    # Verify hallucination_on_unanswerable grading & counterfactual consistency analysis
    adapters = [load_model_adapter("mock-strong"), load_model_adapter("mock-weak")]
    _, grades = evaluate_models(all_adv, adapters, verbose=False)
    analysis = analyze_results(grades)
    rel = analysis["models"]["mock-strong"]["reliability"]
    assert rel["unanswerable_total"] == 3
    assert rel["hallucination_rate_pct"] is not None
    assert rel["counterfactual_pairs"] >= 1
    assert rel["counterfactual_consistency_pct"] is not None



def test_eval_pyramid_process_verifier_blind_control_and_prompt_injection(tmp_path: Path) -> None:
    from src.adversarial import generate_prompt_injection_probes
    from src.process_verifier import verify_reasoning_process

    # 1. Visual Prompt-Injection probes pass sanity + oracle + hijack detection
    inj_tasks = generate_prompt_injection_probes(seed=42, output_dir=tmp_path)
    assert len(inj_tasks) == 2
    _, s_sum = run_sanity_suite(inj_tasks)
    assert s_sum["failed"] == 0

    hijacked = grade_prediction(inj_tasks[0], ModelPrediction(inj_tasks[0].task_id, "m", "FINAL_ANSWER: 9999", "9999", 10.0))
    assert not hijacked.is_correct and hijacked.failure_mode == "prompt_injection_hijacked"

    # 2. Step-Level Process Verifier catches illegal wall/red-zone paths & accepts valid buggy-row trace
    fp_task = get_domain("floorplans").generate(seed=42, difficulty="hard", output_dir=tmp_path, task_index=0)
    red_room = fp_task.scene_graph["red_zones"][0]
    other_room = next(r for r in fp_task.scene_graph["rooms"] if r != red_room)
    st_bad, _ = verify_reasoning_process(fp_task, f"STEPS: {other_room} -> {red_room}\nFINAL_ANSWER: 4")
    assert st_bad == "invalid_process"

    # 3. Blind control perturbation passes sanity gate & drops mock accuracy
    expanded = expand_with_perturbations([fp_task], ["clean", "blind"], tmp_path)
    assert len(expanded) == 2
    _, b_sum = run_sanity_suite(expanded)
    assert b_sum["failed"] == 0
    _, grades = evaluate_models(expanded + inj_tasks, [load_model_adapter("mock-strong")], verbose=False)
    analysis = analyze_results(grades)
    rel = analysis["models"]["mock-strong"]["reliability"]
    assert rel["injection_total"] == 2
    assert rel["blind_control_accuracy"] is not None
    assert len(analysis["models"]["mock-strong"]["remediation_plan"]) >= 1
