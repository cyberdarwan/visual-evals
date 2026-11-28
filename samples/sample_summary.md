# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-11-28 15:24 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 72
- **Sanity Gates:** 72/72 passed
- **Independent Oracle Ground-Truth Audit:** 72/72 verified

## Executive Findings

- Top model: 'mock-strong' achieved 69.4% accuracy (95% CI: 58.0%–78.9%) at an estimated $0.11 per 1,000 tasks (p50 latency 26.7 ms).
- Benchmark discriminates cleanly between models: +23.6 percentage points separating 'mock-strong' over 'mock-weak'.
- Most challenging visual domain: 'floorplans' (mean accuracy 50.0% across evaluated models).
- Dominant failure mode: 'spatial_or_path_error' accounted for 24 errors.
- Real-world robustness impact: 'mock-weak' accuracy shifted by -37.5 pts under 'scan_noise' degradation.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `mock-strong` | **69.4%** (58.0–78.9%) | 87.5% | 75.0% | 45.8% | 26.7 / 41.2 ms | $0.11 |
| `mock-weak` | **45.8%** (34.8–57.3%) | 70.8% | 33.3% | 33.3% | 29.8 / 42.3 ms | $0.04 |

## 2. Accuracy by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `mock-strong` | 72.2% | 83.3% | 55.6% | 66.7% |
| `mock-weak` | 44.4% | 38.9% | 44.4% | 55.6% |

## 3. Real-World Robustness Stress Test (Clean vs. Perturbed)

| Model | clean | compressed | scan_noise | Max Drop |
| :--- | ---: | ---: | ---: | ---: |
| `mock-strong` | 75.0% | 75.0% | 58.3% | -16.7 pts |
| `mock-weak` | 62.5% | 50.0% | 25.0% | -37.5 pts |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `spatial_or_path_error` | 24 |
| `off_by_one_or_minor_drift` | 16 |
| `legend_or_comparison_error` | 9 |
| `arithmetic_or_reading_error` | 8 |
| `boolean_inversion` | 2 |
| `missed_or_misclassified_ui_defect` | 1 |
| `wrong_entity_or_choice` | 1 |
