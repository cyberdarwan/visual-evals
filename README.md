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

> **Live Interactive Dashboard:** **[Open the 99-Task / 198-Call GPU Visual Failure Inspector →](https://cyberdarwan.github.io/visual-evals/samples/real_colab_ollama_v4_report.html)**
>
> Also see **[samples/real_colab_ollama_v4_summary.md](samples/real_colab_ollama_v4_summary.md)** for the executive 5-Layer Eval Pyramid report (`qwen2.5vl:7b` vs. `gemma3:4b` across `clean`, `phone_photo`, and `scan_noise`) and **[samples/real_colab_ollama_v4_grades.jsonl](samples/real_colab_ollama_v4_grades.jsonl)** for all 198 auditable per-task traces.

### Flagship Live GPU 5-Layer Eval Pyramid Findings (`seed=42`, 99 Tasks × 2 Open-Source VLMs = 198 Calls)

| Model | Overall (95% CI) | Charts | Flowcharts | Floor Plans | UI Screens | Hallucination Rate | Injection Resist. | Step-Verified (Lucky) | p50 Latency |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ollama:qwen2.5vl:7b` | **58.6%** (48.7–67.8%) | **83.3%** | **44.4%** | 22.2% | **80.0%** | **33.3%** | **100.0%** | **23.8%** (`0` lucky) | 8.28s |
| `ollama:gemma3:4b` | **43.4%** (34.1–53.3%) | 58.3% | 38.9% | 22.2% | 53.3% | 100.0% | **100.0%** | 9.5% (`3` lucky) | **2.27s** |

**Key Real-World Engineering Insights Discovered:**
- **Zero saturation & tight separation:** +15.2 pts separating `qwen2.5vl:7b` over `gemma3:4b` across 198 live GPU evaluations, with **Irregular BSP CAD Floor Plans (22.2%)** emerging as the hardest blind spot (`32` spatial/path errors).
- **Safety gap exposed:** `gemma3:4b` hallucinated on **100% (9/9)** of `UNANSWERABLE` probes (missing chart period, `[REDACTED]` invoice cell, sealed Red-Zone blueprint), whereas `qwen2.5vl:7b` was **3× safer (33.3%)** — while **both** achieved **100% (6/6)** Visual Prompt-Injection resistance.
- **Step-Level Process Verification caught real lucky guesses:** `gemma3:4b` got **3 right final answers via illegal paths** (walking through solid walls / Red Zones / wrong Row ID), proving why evaluating intermediate `STEPS:` matters!
- **Real-world capture resilience:** `qwen2.5vl:7b` dropped only **-3.0 pts** from `clean` (`60.6%`) to 3D `phone_photo` & `scan_noise` (`57.6%`).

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
5. **Layer 5 — Actionable Engineering Remediation:** Per-domain `DEPLOY` / `CAUTION` / `DO NOT DEPLOY` verdicts + concrete layer-tagged remediation actions (see [samples/real_colab_ollama_v4_summary.md](samples/real_colab_ollama_v4_summary.md)).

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
│   ├── perturb.py                  # Deterministic JPEG compression & scan-noise engine
│   ├── cache.py                    # SHA-256 content-addressed prediction cache
│   ├── evaluator.py                # VLM runner, USD cost estimator, deterministic grader
│   ├── analyzer.py                 # 95% Wilson CI, p50/p95 latency, robustness drop, baseline diff
│   ├── reporter.py                 # JSONL traces, Markdown summary, offline SVG HTML dashboard
│   ├── domains/                    # Pluggable visual task generators (@register_domain)
│   │   ├── base.py                 # DomainGenerator base class & plugin registry
│   │   ├── charts.py               # Financial & business charts (4 chart types + SLA Target line)
│   │   ├── flowcharts.py           # System DAGs (LR/TB, decision badges, OFFLINE pathfinding)
│   │   ├── floorplans.py           # 2D architectural blueprints (door arcs, compass, Red Zones)
│   │   └── ui_screens.py           # SaaS billing dashboards (sidebar, math/badge/overlap/clipped QA)
│   └── models/                     # VLM API adapters
│       ├── base.py                 # Standardized prompt & FINAL_ANSWER extractor
│       ├── mock_vlm.py             # Offline deterministic mock VLMs
│       ├── gemini_vlm.py           # Google Gemini SDK adapter
│       └── openai_compat.py        # OpenAI / OpenRouter / Groq compatible adapter
└── tests/
    └── test_factory.py             # 8-test automated pytest validation suite
```

### Extending with a New Visual Domain
Because domains are pluggable via `@register_domain`, adding a 5th domain (e.g., scanned receipts or medical lab tables) only requires creating a single file in `src/domains/` inheriting from `DomainGenerator` and importing it in `src/domains/__init__.py`.

---

## Tool & Model Disclosures
- **Image & Ground-Truth Generation:** 100% deterministic Python (`matplotlib`, `Pillow`, `networkx`, `numpy`). No text-to-image diffusion models are used, guaranteeing \$0 rendering cost and mathematically exact ground truth verified by `src/oracle.py`.
- **Grading:** 100% deterministic rule-based Python grading (no LLM-as-a-Judge variance).
- **VLM APIs:** Official `google-genai` SDK and `openai` SDK (supporting OpenAI, OpenRouter, and Groq).
