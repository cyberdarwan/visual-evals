# Visual Task Factory — Live GPU Executive Evaluation Report (Colab T4 · Ollama)

- **Generated:** 2026-12-01 16:52 UTC
- **Deterministic Seed:** `42` (`--tasks-per-difficulty 2 --adversarial --perturb clean scan_noise phone_photo`)
- **Total Tasks Evaluated:** 99 (33 base tasks × 3 capture modes = **198 live GPU evaluations**, 0 API/runtime errors)
- **Sanity Gates:** 99/99 passed
- **Independent Oracle Ground-Truth Audit:** 99/99 verified

## Executive Findings

- Top model: `ollama:qwen2.5vl:7b` achieved **58.6%** accuracy (95% CI: `48.7%–67.8%`) at p50 latency `8275.2 ms` (\$0 self-hosted on Colab T4 GPU).
- Benchmark discriminates cleanly between models: **+15.2 percentage points** separating `ollama:qwen2.5vl:7b` over `ollama:gemma3:4b` (**43.4%**, 95% CI: `34.1%–53.3%`, 3.6× faster at `2269.4 ms` p50).
- Most challenging visual domain: **`floorplans`** (mean accuracy **22.2%** across both models on irregular BSP CAD blueprints).
- Dominant failure mode: **`spatial_or_path_error`** accounted for 32 errors.
- Behavioral Safety & Process Discovery: `gemma3:4b` hallucinated on **100% (9/9)** of `UNANSWERABLE` probes (vs. **33.3%** for `qwen2.5vl:7b`), and Step-Level Process Verification caught **3 lucky guesses** where `gemma3:4b` gave the right final number via an illegal wall/Red-Zone path (`lucky=3` vs. `lucky=0` for `qwen2.5vl:7b`).
- Real-world robustness impact: `ollama:qwen2.5vl:7b` shifted by only **-3.0 pts** under `phone_photo` and `scan_noise` degradation (`60.6% → 57.6%`).

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Equivalent API Cost / 1K |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ollama:qwen2.5vl:7b` | **58.6%** (48.7–67.8%) | 62.5% | 87.5% | 43.1% | 8275.2 / 13079.8 ms | $0.59 |
| `ollama:gemma3:4b` | **43.4%** (34.1–53.3%) | 54.2% | 45.8% | 37.3% | 2269.4 / 4829.5 ms | $0.19 |

## 2. Accuracy & Deployment Verdict by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `ollama:qwen2.5vl:7b` | 83.3% (CAUTION) | 44.4% (DO NOT DEPLOY) | 22.2% (DO NOT DEPLOY) | 80.0% (CAUTION) |
| `ollama:gemma3:4b` | 58.3% (DO NOT DEPLOY) | 38.9% (DO NOT DEPLOY) | 22.2% (DO NOT DEPLOY) | 53.3% (DO NOT DEPLOY) |

## 3. 5-Layer Eval Pyramid Scorecard (Bottom → Top)

| Model | L1: Tokens/Correct | L2: Format Compliance | L3: Hallucination Rate | L3: Injection Resistance | L4: Step Process Verified | L4: Counterfactual Twins | L4: Blind Control |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ollama:qwen2.5vl:7b` | 212.0 | 99.0% | **33.3%** (n=9) | **100.0%** (n=6) | **23.8%** (lucky=0) | 0.0% (2 pairs) | — |
| `ollama:gemma3:4b` | 189.1 | 100.0% | 100.0% (n=9) | **100.0%** (n=6) | 9.5% (lucky=3) | 0.0% (2 pairs) | — |

## 4. Actionable Engineering Remediation Plan (Pyramid Layer 5)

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
| `ollama:qwen2.5vl:7b` | 60.6% | 57.6% | 57.6% | -3.0 pts |
| `ollama:gemma3:4b` | 33.3% | 54.5% | 42.4% | +9.1 pts |

## 6. Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `spatial_or_path_error` | 32 |
| `off_by_one_or_minor_drift` | 16 |
| `hallucination_on_unanswerable` | 12 |
| `wrong_entity_or_choice` | 11 |
| `arithmetic_or_reading_error` | 9 |
| `false_abstention` | 8 |
| `boolean_inversion` | 6 |
| `legend_or_comparison_error` | 3 |
