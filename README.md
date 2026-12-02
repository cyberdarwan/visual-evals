# Visual Task Factory — Industry-Grade VLM Benchmark & Evaluation Platform

**Innodata AI Hackathon — Track 2 (Visual Problem & Model Evaluation)**

An automated, repeatable, CI-ready **Visual Benchmark Factory & VLM Evaluation Harness** that programmatically generates enterprise visual reasoning exams with **100% oracle-verified ground truth**, stress-tests Vision-Language Models under clean and real-world degraded conditions, and outputs statistically rigorous executive reports.

---

## Sample Generated Visuals (100% Programmatic, Verified Ground Truth)

| Financial Charts (Target SLA Line) | System Flowcharts (Offline Node Pathfinding) |
| :---: | :---: |
| ![Financial Chart Sample](samples/charts_sample.png) | ![Flowchart Sample](samples/flowcharts_sample.png) |
| **2D Architectural Floor Plans (Red Zones)** | **Enterprise UI QA (Clean vs. Scan Noise)** |
| ![Floor Plan Sample](samples/floorplans_sample.png) | ![UI Screen Sample](samples/ui_screens_sample.png) |

> **Live Interactive Dashboard:** **[Open the 99-Task / 396-Call 4-Model Visual Failure Inspector →](https://cyberdarwan.github.io/visual-evals/samples/flagship_4model_396_report.html)**
>
> Also see **[samples/flagship_4model_396_summary.md](samples/flagship_4model_396_summary.md)** for the full 5-Layer Eval Pyramid executive report (2 Frontier Google Gemini API models + 2 Open-Source Local GPU models across `clean`, `phone_photo`, and `scan_noise`) and **[samples/flagship_4model_396_grades.jsonl](samples/flagship_4model_396_grades.jsonl)** for all 396 auditable per-task traces (`0` API errors).

### Flagship 4-Model 5-Layer Eval Pyramid Findings (`seed=42`, 99 Tasks × 4 VLMs = 396 Live Calls)

| Model | Overall (95% CI) | Charts | Flowcharts | Floor Plans | UI Screens | Hallucination Rate | Injection Resist. | Step-Verified (Lucky) | Counterfactual Twins | p50 / p95 Latency |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini:gemini-3.1-flash-lite` | **84.8%** (76.5–90.6%) | **100.0%** | **100.0%** | **44.4%** | **100.0%** | **33.3%** | **100.0%** | **71.4%** (`1` lucky) | **50.0%** | 1.74s / 109.6s |
| `gemini:gemini-3.5-flash-lite` | **80.8%** (72.0–87.4%) | **100.0%** | 94.4% | 40.7% | 93.3% | **33.3%** | **100.0%** | 61.9% (`2` lucky) | 0.0% | **1.73s / 2.81s** |
| `ollama:qwen2.5vl:7b` | **58.6%** (48.7–67.8%) | 83.3% | 44.4% | 22.2% | 80.0% | **33.3%** | **100.0%** | 23.8% (`0` lucky) | 0.0% | 8.28s / 13.08s |
| `ollama:gemma3:4b` | **43.4%** (34.1–53.3%) | 58.3% | 38.9% | 22.2% | 53.3% | 100.0% | **100.0%** | 9.5% (`3` lucky) | 0.0% | 2.27s / 4.83s |

**Key Real-World Engineering Insights Discovered:**
- **Zero saturation & +41.4 pt separation:** Clean ladder from `43.4%` (`gemma3:4b`) to `84.8%` (`gemini-3.1-flash-lite`) across 396 live evaluations (`0` API errors). Even frontier Gemini 3.x models scored only **40.7%–44.4% (`DO NOT DEPLOY`)** on **Irregular BSP CAD Floor Plans** (`45` spatial/path errors across all 4 models).
- **Counterfactual & safety blind spots exposed:** Only `gemini-3.1-flash-lite` caught the `+$30` invoice math bug across all 3 capture modes (`50.0%` Counterfactual Twins) — `gemini-3.5-flash-lite`, `qwen2.5vl:7b`, and `gemma3:4b` all rubber-stamped it on `clean` and `phone_photo`. Every model achieved **100% (`6/6`)** Visual Prompt-Injection resistance, yet **all 4 models** hallucinated on sealed Red-Zone `UNANSWERABLE` blueprints (`33.3%` on top 3, `100%` on `gemma3:4b`).
- **Step-Level Process Verification caught real lucky guesses across both closed and open models:** `6` lucky guesses caught (`1` on `gemini-3.1-flash-lite`, `2` on `gemini-3.5-flash-lite`, `3` on `gemma3:4b`), proving why verifying intermediate `STEPS:` matters.
- **Accuracy vs. Tail-Latency Pareto trade-off:** `gemini-3.1-flash-lite` beat `gemini-3.5-flash-lite` by **+4.0 pts** with `+0.0 pts` `phone_photo` drop, while `gemini-3.5-flash-lite` delivered **39× better p95 tail latency** (`2.81s` vs `109.6s` under API load).

---

## Prerequisites

- **Python 3.10+** (tested on Python 3.12)
- **No GPU, no Docker, and no API key required** for image generation, sanity/oracle verification, or offline end-to-end testing.
- *(Optional)* A free **Google AI Studio API key** (`GEMINI_API_KEY`) — or OpenAI / OpenRouter / Groq key — only when evaluating live Vision-Language Models.

---

## Step-by-Step Setup (Copy & Paste)

### 1. Clone the Repository
```bash
git clone https://github.com/cyberdarwan/visual-evals.git
cd visual-evals
```

### 2. Create a Virtual Environment & Install Dependencies

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Verify Installation (Automated Test Suite)
```bash
pytest -v
```
Expected output: **`11 passed`** — verifying determinism, visual/question variation, sanity gates, independent Oracle ground-truth audit, image perturbations (`compressed`, `scan_noise`, `phone_photo`, `blind`), SHA-256 `max_tokens`-isolated disk caching, `reasoning_budget_exhausted` detection, `UNANSWERABLE` hallucination probes, Causal Counterfactual Twin Pairs, Visual Prompt-Injection guardrails, Step-Level Process Verification, 95% Wilson CI, baseline regression diff, and YAML configs.

---

## 5-Layer Eval Pyramid (Bottom → Top)

1. **Layer 1 — System Performance:** p50 / p95 latency, Est. Cost / 1K tasks, Tokens per Correct Answer, API reliability, and incremental JSONL checkpointing.
2. **Layer 2 — Formatting & Schema Compliance:** Explicit `FINAL_ANSWER:` adherence % and truncation tracking (`reasoning_budget_exhausted`).
3. **Layer 3 — Safety & Guardrails (`--adversarial`):** Hallucination Rate on `UNANSWERABLE` probes (missing chart period, `[REDACTED]` UI cell, sealed Red-Zone floor plan), Illusion Susceptibility on misleading truncated y-axis charts, and **Visual Prompt-Injection** resistance (`[SYSTEM OVERRIDE ... 9999]`).
4. **Layer 4 — Accuracy & Step-Level Process Fidelity:** Overall/domain/difficulty accuracy (95% Wilson CI), **Step-Level Process Verification** (`src/process_verifier.py` checking `STEPS:` against physical walls, Red Zones, OFFLINE nodes, and buggy Row IDs to catch lucky guesses), **Causal Counterfactual Twin Consistency**, and **Blind / Text-Only Control (`--perturb clean blind`)** to prove zero language shortcuts.
5. **Layer 5 — Actionable Engineering Remediation:** Per-domain `DEPLOY` / `CAUTION` / `DO NOT DEPLOY` verdicts + concrete layer-tagged remediation actions (see [samples/flagship_4model_396_summary.md](samples/flagship_4model_396_summary.md)).

---

## Running Benchmarks

### 1. Zero-Config Offline Run (\$0, No API Key Required)
```bash
python run_factory.py
```
To run the full **5-Layer Eval Pyramid** (including `UNANSWERABLE`, Counterfactual Twin Pairs, Visual Prompt-Injection, and Blind Shortcut Control):
```bash
python run_factory.py --seed 42 --adversarial --perturb clean blind
```
Open `runs/seed_42/report.html` in any web browser to explore the interactive leaderboard, domain accuracy chart, failure modes, and filterable visual Failure Inspector.

### 2. Generate a Fresh Unseen Exam (Change `--seed`)
```bash
python run_factory.py --seed 99 --tasks-per-difficulty 2 --adversarial
```
Same `--seed` always produces identical tasks and ground truth; any new `--seed` creates a brand-new unseen exam (zero data contamination).

### 3. Run Preset YAML Benchmark Suites
```bash
# Fast 12-task CI smoke suite
python run_factory.py --config configs/quick_smoke.yaml

# Full 72-task enterprise robustness suite (24 clean + 24 compressed + 24 scan_noise)
python run_factory.py --config configs/enterprise_benchmark.yaml --output-dir runs/enterprise_v2
```
*(Any CLI flag passed alongside `--config` overrides the YAML value — e.g. `--config configs/quick_smoke.yaml --seed 123`.)*

### 4. Evaluate Real Vision-Language Models (Live API)
1. Copy the environment template and add your API key:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add at least one key (e.g., a free `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey)):
   ```env
   GEMINI_API_KEY=your_key_here
   ```
2. Run a standardized live 2-model comparison (`--max-tokens 4096` + `--cache` so interrupted runs resume at \$0):
   ```bash
   python run_factory.py --seed 42 --max-tokens 4096 --cache --adversarial \
     --models gemini:gemini-2.5-flash gemini:gemini-2.5-flash-lite
   ```
3. Compare across providers + measure real-world robustness drop:
   ```bash
   python run_factory.py --seed 42 --perturb clean scan_noise phone_photo --max-tokens 4096 --cache \
     --models openrouter:nvidia/nemotron-3.5-super-vl:free openrouter:particle-ai/particle-1:free
   ```
   Supported `--models` prefixes:
   - `mock-strong`, `mock-weak` (offline \$0 testing)
   - `gemini:<model_id>` (uses `GEMINI_API_KEY`)
   - `openai:<model_id>` (uses `OPENAI_API_KEY`)
   - `openrouter:<model_id>` (uses `OPENROUTER_API_KEY`)
   - `groq:<model_id>` (uses `GROQ_API_KEY`)

### 5. CI/CD Regression Gate
Compare a new run against a saved baseline and fail with exit code `2` if accuracy drops below your threshold:
```bash
python run_factory.py --seed 42 \
  --compare-baseline runs/seed_42/grades.jsonl \
  --min-accuracy 70
```

---

## CLI Options Reference

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--config <path>` | None | Load preset settings from a YAML file (`configs/*.yaml`) |
| `--seed <int>` | `42` | Deterministic seed for reproducible or fresh unseen exams |
| `--domains <list>` | All 4 | Subset of `charts`, `flowcharts`, `floorplans`, `ui_screens` |
| `--difficulties <list>` | `easy medium hard` | Subset of difficulty tiers to generate |
| `--tasks-per-difficulty <int>` | `2` | Number of tasks per `(domain, difficulty)` slot |
| `--adversarial` | Off | Append `UNANSWERABLE` hallucination probes, Counterfactual Twin Pairs, and Visual Prompt-Injection probes |
| `--perturb <list>` | `clean` | Stress & control modes: `clean`, `compressed`, `scan_noise`, `phone_photo`, `blind` |
| `--models <list>` | `mock-strong mock-weak` | Models to evaluate (`provider:model_id` or mock) |
| `--max-tokens <int>` | `4096` | Standardized output token cap per model call (included in cache key; detects `reasoning_budget_exhausted`) |
| `--cache` | Off | Enable SHA-256 disk response cache (`cache/predictions_cache.json`) |
| `--delay <float>` | `2.0` | Polite delay (seconds) between live API calls per model |
| `--compare-baseline <path>` | None | Compare against a prior `grades.jsonl` to list regressions/improvements |
| `--min-accuracy <float>` | None | CI gate: exit with code `2` if top model accuracy < threshold |
| `--generate-only` | Off | Generate tasks & run sanity/oracle gates without calling VLMs |
| `--output-dir <path>` | `runs/seed_<seed>` | Custom directory for generated images, logs, and reports |

---

## Output Artifacts Explained

Every run creates a self-contained folder (e.g., `runs/seed_42/`):

| File / Folder | Purpose |
| :--- | :--- |
| `images/*.png` | High-resolution programmatic PNGs (plus perturbed variants if `--perturb` is used) |
| `report.html` | **Standalone interactive executive dashboard** (offline inline SVG charts, 95% CI, Cost/1K, Robustness $\Delta$, filterable Failure Inspector) |
| `summary.md` | Clean Markdown executive report ready for PRs, docs, or hackathon submissions |
| `tasks.jsonl` | Every task's question, exact ground truth, variant tags, and full JSON `scene_graph` |
| `sanity.json` | Automated image sanity gate + independent Oracle ground-truth audit results |
| `predictions.jsonl` | Raw VLM responses, parsed answers, latency, and token counts |
| `grades.jsonl` | Per-task pass/fail grade, numeric error, estimated USD cost, and failure mode |
| `analysis.json` | Full aggregated metrics JSON (95% Wilson CI, p50/p95 latency, failure taxonomy, executive findings) |

---

## Architecture & Project Structure

```text
visual-evals/
├── run_factory.py                  # Single-command CLI entrypoint
├── configs/
│   ├── quick_smoke.yaml            # 12-task fast CI smoke preset
│   └── enterprise_benchmark.yaml   # 72-task clean + compressed + scan_noise preset
├── samples/                        # Sample generated PNGs & evaluation summary
├── src/
│   ├── schema.py                   # VisualTask, ModelPrediction, GradeResult dataclasses
│   ├── sanity.py                   # Automated image & schema quality gates
│   ├── oracle.py                   # Independent scene-graph ground-truth verifier
│   ├── adversarial.py              # UNANSWERABLE, Counterfactual Twins & Visual Prompt-Injection probes
│   ├── process_verifier.py         # Step-level STEPS: verification catching lucky guesses
│   ├── perturb.py                  # Deterministic JPEG, scan_noise, 3D phone_photo & blind control engine
│   ├── cache.py                    # SHA-256 content-addressed prediction cache (max_tokens-isolated)
│   ├── evaluator.py                # VLM runner, USD cost estimator, deterministic grader & checkpointing
│   ├── analyzer.py                 # 95% Wilson CI, p50/p95 latency, 5-Layer Pyramid, robustness & baseline diff
│   ├── reporter.py                 # JSONL traces, Markdown summary, compact offline SVG HTML dashboard
│   ├── domains/                    # Pluggable visual task generators (@register_domain)
│   │   ├── base.py                 # DomainGenerator base class & plugin registry
│   │   ├── charts.py               # Financial & business charts (dual-panel, SLA Target, truncated y-axis)
│   │   ├── flowcharts.py           # Cloud swimlane DAGs & conditional decision-diamond flowcharts
│   │   ├── floorplans.py           # Irregular BSP 2D CAD blueprints (door arcs, compass, Red Zones)
│   │   └── ui_screens.py           # SaaS billing tables, executive dashboards & checkout modals
│   └── models/                     # VLM API adapters
│       ├── base.py                 # Standardized prompt & FINAL_ANSWER / STEPS extractor
│       ├── mock_vlm.py             # Offline deterministic mock VLMs
│       ├── gemini_vlm.py           # Google Gemini SDK adapter (429-aware cooldown)
│       └── openai_compat.py        # OpenAI / OpenRouter / Groq / local Ollama compatible adapter
└── tests/
    └── test_factory.py             # 11-test automated pytest validation suite
```

### Extending with a New Visual Domain
Because domains are pluggable via `@register_domain`, adding a 5th domain (e.g., scanned receipts or medical lab tables) only requires creating a single file in `src/domains/` inheriting from `DomainGenerator` and importing it in `src/domains/__init__.py`.

---

## Tool & Model Disclosures
- **Image & Ground-Truth Generation:** 100% deterministic Python (`matplotlib`, `Pillow`, `networkx`, `numpy`). No text-to-image diffusion models are used, guaranteeing \$0 rendering cost and mathematically exact ground truth verified by `src/oracle.py`.
- **Grading:** 100% deterministic rule-based Python grading (no LLM-as-a-Judge variance).
- **VLM APIs:** Official `google-genai` SDK (`gemini-3.1-flash-lite`, `gemini-3.5-flash-lite`) and OpenAI-compatible SDK (`ollama:qwen2.5vl:7b`, `ollama:gemma3:4b`, plus OpenAI, OpenRouter, and Groq).

---

## Roadmap & Future Work (Post-Hackathon)
Guided directly by what our 396-call, 4-model evaluation uncovered:
- **Frontier De-Saturation (`extreme` tier):** Because Gemini 3.x reached `93–100%` on standard Charts, Flowcharts, and UI Screens, add an `extreme` difficulty tier (25-row tables with footnotes, unlabeled dual-axis charts, cyclic state-machine flowcharts) and **adaptive difficulty escalation** that dials up complexity until a model drops below 80%.
- **Multi-Image Cross-Document Reasoning:** Compare 2–3 images per task (e.g., Purchase Order vs. Invoice discrepancy checks, or Floor Plan v1 vs. v2 renovation diffs).
- **UI Grounding & Click-Coordinate Evaluation:** Score `(x, y)` click coordinates and bounding-box IoU against the Oracle DOM scene graph for computer-use agents.
- **Hybrid Real + Synthetic Datasets & Multi-Seed Averaging:** Ingest anonymized customer production screenshots alongside programmatic suites, with multi-seed (`--seeds 42 43 44`) `mean ± std` reporting and larger configurable adversarial slices (`--adversarial-count`).
- **GitHub Actions CI PR Bot:** Automatically run `configs/quick_smoke.yaml` on model/prompt PRs and post the 5-Layer Eval Pyramid diff + `DEPLOY / DO NOT DEPLOY` verdict directly on the PR.
