# Visual Task Factory — Executive Evaluation Report

- **Generated:** 2026-11-28 20:28 UTC
- **Deterministic Seed:** `42`
- **Total Tasks Evaluated:** 24
- **Sanity Gates:** 24/24 passed
- **Independent Oracle Ground-Truth Audit:** 24/24 verified

## Executive Findings

- Top model: 'groq:qwen/qwen3.8-27b' achieved 66.7% accuracy (95% CI: 46.7%–82.0%) at an estimated $0.98 per 1,000 tasks (p50 latency 18123.0 ms).
- Most challenging visual domain: 'flowcharts' (mean accuracy 33.3% across evaluated models).
- Dominant failure mode: 'spatial_or_path_error' accounted for 5 errors.

## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)

| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `groq:qwen/qwen3.8-27b` | **66.7%** (46.7–82.0%) | 100.0% | 75.0% | 25.0% | 18123.0 / 41541.9 ms | $0.98 |

## 2. Accuracy by Visual Domain

| Model | Charts | Flowcharts | Floor Plans | UI Screens |
| :--- | ---: | ---: | ---: | ---: |
| `groq:qwen/qwen3.8-27b` | 100.0% | 33.3% | 66.7% | 66.7% |

## Failure Mode Taxonomy

| Failure Mode | Count |
| :--- | ---: |
| `spatial_or_path_error` | 5 |
| `arithmetic_or_reading_error` | 2 |
| `empty_or_unparseable` | 1 |
