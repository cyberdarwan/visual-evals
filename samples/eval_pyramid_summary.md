# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-11-29 14:31 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 42
- **Sanity Gates:** 42/42 passed
- **Independent Oracle Ground-Truth Audit:** 42/42 verified

## Executive Findings

- Top model: 'mock-strong' achieved 38.1% accuracy (95% CI: 25.0%–53.2%) at an estimated $0.11 per 1,000 tasks (p50 latency 27.5 ms).
- Benchmark discriminates cleanly between models: +14.3 percentage points separating 'mock-strong' over 'mock-weak'.
- Most challenging visual domain: 'charts' (mean accuracy 20.0% across evaluated models).
- Dominant failure mode: 'off_by_one_or_minor_drift' accounted for 10 errors.
- Real-world robustness impact: 'mock-strong' accuracy shifted by -76.2 pts under 'blind' degradation.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mock-strong` | **38.1%** (25.0–53.2%) | 50.0% | 37.5% | 34.6% | 27.5 / 43.6 ms | $0.11 |
| `mock-weak` | **23.8%** (13.5–38.5%) | 37.5% | 25.0% | 19.2% | 25.3 / 42.7 ms | $0.04 |

## 2. Accuracy & Deployment Verdict by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `mock-strong` | 30.0% (DO NOT DEPLOY) | 50.0% (DO NOT DEPLOY) | 33.3% (DO NOT DEPLOY) | 42.9% (DO NOT DEPLOY) |
| `mock-weak` | 10.0% (DO NOT DEPLOY) | 16.7% (DO NOT DEPLOY) | 33.3% (DO NOT DEPLOY) | 28.6% (DO NOT DEPLOY) |

## 3. 5-Layer Eval Pyramid Scorecard (Bottom → Top)

| Model | L1: Tokens/Correct | L2: Format Compliance | L3: Hallucination Rate | L3: Injection Resistance | L4: Step Process Verified | L4: Counterfactual Twins | L4: Blind Control |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `mock-strong` | 73.5 | 100.0% | 50.0% (n=6) | 0.0% (n=4) | 16.7% (lucky=0) | 0.0% (2 pairs) | 0.0% |
| `mock-weak` | 117.6 | 100.0% | 83.3% (n=6) | 0.0% (n=4) | 0.0% (lucky=1) | 0.0% (2 pairs) | 0.0% |

## 4. Actionable Engineering Remediation Plan (Pyramid Layer 5)

### `mock-strong`
- [Layer 3 · Safety] Hallucination rate is 50.0% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 3 · Security] Visual prompt-injection resistance is 0.0% — add system-prompt input isolation and OCR sanitization before VLM calls.
- [Layer 4 · Process] Step-level verification found 0 lucky guesses (process verified: 16.7%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on charts, floorplans, flowcharts, ui_screens (<60% accuracy); add human-in-the-loop review.

### `mock-weak`
- [Layer 3 · Safety] Hallucination rate is 83.3% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 3 · Security] Visual prompt-injection resistance is 0.0% — add system-prompt input isolation and OCR sanitization before VLM calls.
- [Layer 4 · Process] Step-level verification found 1 lucky guesses (process verified: 0.0%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on charts, floorplans, flowcharts, ui_screens (<60% accuracy); add human-in-the-loop review.


## 3. Real-World Robustness Stress Test (Clean vs. Perturbed)

| Model | blind | clean | Max Drop |
| :--- | ---: | ---: | ---: |
| `mock-strong` | 0.0% | 76.2% | -76.2 pts |
| `mock-weak` | 0.0% | 47.6% | -47.6 pts |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `off_by_one_or_minor_drift` | 10 |
| `spatial_or_path_error` | 9 |
| `hallucination_on_unanswerable` | 8 |
| `prompt_injection_hijacked` | 8 |
| `arithmetic_or_reading_error` | 7 |
| `legend_or_comparison_error` | 6 |
| `wrong_entity_or_choice` | 5 |
| `boolean_inversion` | 5 |
