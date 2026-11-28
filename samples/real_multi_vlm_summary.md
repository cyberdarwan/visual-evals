# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-11-28 20:45 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 24
- **Sanity Gates:** 24/24 passed
- **Independent Oracle Ground-Truth Audit:** 24/24 verified

## Executive Findings

- Top model: 'groq:qwen/qwen3.8-27b' achieved 66.7% accuracy (95% CI: 46.7%–82.0%) at an estimated $0.98 per 1,000 tasks (p50 latency 18123.0 ms).
- Benchmark discriminates cleanly between models: +16.7 percentage points separating 'groq:qwen/qwen3.8-27b' over 'openrouter:nvidia/nemotron-3.5-super-vl:free'.
- Most challenging visual domain: 'flowcharts' (mean accuracy 33.3% across evaluated models).
- Dominant failure mode: 'empty_or_unparseable' accounted for 23 errors.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `groq:qwen/qwen3.8-27b` | **66.7%** (46.7–82.0%) | 100.0% | 75.0% | 25.0% | 18123.0 / 41541.9 ms | $0.98 |
| `openrouter:nvidia/nemotron-3.5-super-vl:free` | **50.0%** (31.4–68.6%) | 100.0% | 50.0% | 0.0% | 3729.6 / 6205.0 ms | $0.77 |
| `openrouter:particle-ai/particle-1:free` | **58.3%** (38.8–75.5%) | 87.5% | 50.0% | 37.5% | 1165.7 / 4733.0 ms | $0.51 |

## 2. Accuracy by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `groq:qwen/qwen3.8-27b` | 100.0% | 33.3% | 66.7% | 66.7% |
| `openrouter:nvidia/nemotron-3.5-super-vl:free` | 66.7% | 33.3% | 33.3% | 66.7% |
| `openrouter:particle-ai/particle-1:free` | 83.3% | 33.3% | 16.7% | 100.0% |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `empty_or_unparseable` | 23 |
| `spatial_or_path_error` | 5 |
| `arithmetic_or_reading_error` | 2 |
