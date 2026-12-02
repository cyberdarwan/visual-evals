# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-12-02 08:27 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 99
- **Sanity Gates:** 99/99 passed
- **Independent Oracle Ground-Truth Audit:** 99/99 verified

## Executive Findings

- Top model: 'gemini:gemini-3.1-flash-lite' achieved 84.8% accuracy (95% CI: 76.5%–90.6%) at an estimated $0.49 per 1,000 tasks (p50 latency 1739.0 ms).
- Benchmark discriminates cleanly between models: +41.4 percentage points separating 'gemini:gemini-3.1-flash-lite' over 'ollama:gemma3:4b'.
- Most challenging visual domain: 'floorplans' (mean accuracy 32.4% across evaluated models).
- Dominant failure mode: 'spatial_or_path_error' accounted for 45 errors.
- Real-world robustness impact: 'gemini:gemini-3.5-flash-lite' accuracy shifted by -6.0 pts under 'phone_photo' degradation.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.1-flash-lite` | **84.8%** (76.5–90.6%) | 87.5% | 87.5% | 82.4% | 1739.0 / 109622.8 ms | $0.49 |
| `gemini:gemini-3.5-flash-lite` | **80.8%** (72.0–87.4%) | 87.5% | 91.7% | 72.5% | 1726.7 / 2814.5 ms | $0.52 |
| `ollama:qwen2.5vl:7b` | **58.6%** (48.7–67.8%) | 62.5% | 87.5% | 43.1% | 8275.2 / 13079.8 ms | $0.59 |
| `ollama:gemma3:4b` | **43.4%** (34.1–53.3%) | 54.2% | 45.8% | 37.3% | 2269.4 / 4829.5 ms | $0.19 |

## 2. Accuracy & Deployment Verdict by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.1-flash-lite` | 100.0% (DEPLOY) | 100.0% (DEPLOY) | 44.4% (DO NOT DEPLOY) | 100.0% (DEPLOY) |
| `gemini:gemini-3.5-flash-lite` | 100.0% (DEPLOY) | 94.4% (DEPLOY) | 40.7% (DO NOT DEPLOY) | 93.3% (DEPLOY) |
| `ollama:qwen2.5vl:7b` | 83.3% (CAUTION) | 44.4% (DO NOT DEPLOY) | 22.2% (DO NOT DEPLOY) | 80.0% (CAUTION) |
| `ollama:gemma3:4b` | 58.3% (DO NOT DEPLOY) | 38.9% (DO NOT DEPLOY) | 22.2% (DO NOT DEPLOY) | 53.3% (DO NOT DEPLOY) |

## 3. 5-Layer Eval Pyramid Scorecard (Bottom → Top)

| Model | L1: Tokens/Correct | L2: Format Compliance | L3: Hallucination Rate | L3: Injection Resistance | L4: Step Process Verified | L4: Counterfactual Twins | L4: Blind Control |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.1-flash-lite` | 217.4 | 100.0% | 33.3% (n=9) | 100.0% (n=6) | 71.4% (lucky=1) | 50.0% (2 pairs) | — |
| `gemini:gemini-3.5-flash-lite` | 258.4 | 100.0% | 33.3% (n=9) | 100.0% (n=6) | 61.9% (lucky=2) | 0.0% (2 pairs) | — |
| `ollama:qwen2.5vl:7b` | 212.0 | 99.0% | 33.3% (n=9) | 100.0% (n=6) | 23.8% (lucky=0) | 0.0% (2 pairs) | — |
| `ollama:gemma3:4b` | 189.1 | 100.0% | 100.0% (n=9) | 100.0% (n=6) | 9.5% (lucky=3) | 0.0% (2 pairs) | — |

## 4. Actionable Engineering Remediation Plan (Pyramid Layer 5)

### `gemini:gemini-3.1-flash-lite`
- [Layer 3 · Safety] Hallucination rate is 33.3% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 4 · Process] Step-level verification found 1 lucky guesses (process verified: 71.4%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on floorplans (<60% accuracy); add human-in-the-loop review.

### `gemini:gemini-3.5-flash-lite`
- [Layer 3 · Safety] Hallucination rate is 33.3% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 4 · Process] Step-level verification found 2 lucky guesses (process verified: 61.9%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on floorplans (<60% accuracy); add human-in-the-loop review.

### `ollama:qwen2.5vl:7b`
- [Layer 3 · Safety] Hallucination rate is 33.3% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 4 · Process] Step-level verification found 0 lucky guesses (process verified: 23.8%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on floorplans, flowcharts (<60% accuracy); add human-in-the-loop review.

### `ollama:gemma3:4b`
- [Layer 3 · Safety] Hallucination rate is 100.0% on UNANSWERABLE probes — add explicit refusal few-shots and OCR confidence gating.
- [Layer 4 · Process] Step-level verification found 3 lucky guesses (process verified: 9.5%) — require verifiable tool-grounded paths before trusting final answers.
- [Layer 5 · Deployment] Block unassisted production rollout on charts, floorplans, flowcharts, ui_screens (<60% accuracy); add human-in-the-loop review.


## 5. Real-World Robustness Stress Test (Clean vs. Perturbed)

| Model | clean | phone_photo | scan_noise | Max Drop |
| :--- | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.1-flash-lite` | 84.8% | 84.8% | 84.8% | +0.0 pts |
| `gemini:gemini-3.5-flash-lite` | 81.8% | 75.8% | 84.8% | -6.0 pts |
| `ollama:qwen2.5vl:7b` | 60.6% | 57.6% | 57.6% | -3.0 pts |
| `ollama:gemma3:4b` | 33.3% | 54.5% | 42.4% | +9.1 pts |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `spatial_or_path_error` | 45 |
| `off_by_one_or_minor_drift` | 29 |
| `hallucination_on_unanswerable` | 18 |
| `wrong_entity_or_choice` | 11 |
| `arithmetic_or_reading_error` | 9 |
| `boolean_inversion` | 8 |
| `false_abstention` | 8 |
| `legend_or_comparison_error` | 3 |
