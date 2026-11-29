# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-11-29 09:05 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 24
- **Sanity Gates:** 24/24 passed
- **Independent Oracle Ground-Truth Audit:** 24/24 verified

## Executive Findings

- Top model: 'openrouter:particle-ai/particle-1:free' achieved 95.8% accuracy (95% CI: 79.8%–99.3%) at an estimated $0.89 per 1,000 tasks (p50 latency 979.9 ms).
- Benchmark discriminates cleanly between models: +12.5 percentage points separating 'openrouter:particle-ai/particle-1:free' over 'openrouter:nvidia/nemotron-3.5-super-vl:free'.
- Most challenging visual domain: 'floorplans' (mean accuracy 75.0% across evaluated models).
- Dominant failure mode: 'reasoning_budget_exhausted' accounted for 5 errors.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `openrouter:nvidia/nemotron-3.5-super-vl:free` | **83.3%** (64.1–93.3%) | 87.5% | 87.5% | 75.0% | 3916.3 / 33125.6 ms | $1.61 |
| `openrouter:particle-ai/particle-1:free` | **95.8%** (79.8–99.3%) | 100.0% | 100.0% | 87.5% | 979.9 / 10793.2 ms | $0.89 |

## 2. Accuracy by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `openrouter:nvidia/nemotron-3.5-super-vl:free` | 100.0% | 83.3% | 50.0% | 100.0% |
| `openrouter:particle-ai/particle-1:free` | 100.0% | 83.3% | 100.0% | 100.0% |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `reasoning_budget_exhausted` | 5 |
