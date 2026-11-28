# Visual Task Factory — Industry-Grade VLM Benchmark & Evaluation Platform

**Innodata AI Hackathon — Track 2 (Visual Problem & Model Evaluation)**

An automated, repeatable, CI-ready **Visual Benchmark Factory & VLM Evaluation Harness** that programmatically generates enterprise visual reasoning exams with **100% oracle-verified ground truth**, stress-tests Vision-Language Models under clean and real-world degraded conditions, and outputs statistically rigorous executive reports.

## Sample Generated Visuals (100% Programmatic, Verified Ground Truth)

| Financial Charts (Target SLA Line) | System Flowcharts (Offline Node Pathfinding) |
| :---: | :---: |
| ![Financial Chart Sample](samples/charts_sample.png) | ![Flowchart Sample](samples/flowcharts_sample.png) |
| **2D Architectural Floor Plans (Red Zones)** | **Enterprise UI QA (Clean vs. Scan Noise)** |
| ![Floor Plan Sample](samples/floorplans_sample.png) | ![UI Screen Sample](samples/ui_screens_sample.png) |

> See [samples/sample_summary.md](samples/sample_summary.md) for a sample 72-task robustness evaluation report (including `scan_noise` perturbation like [`samples/ui_screens_scan_noise.png`](samples/ui_screens_scan_noise.png)).

---

## Core Architecture (5 Industry Pillars)

1. **4 Pluggable Enterprise Visual Domains (`src/domains/`):**
   - **`charts`**: Grouped bar, multi-line, stacked bar, and horizontal bar charts with dashed SLA/Target reference lines, unlabeled axes, and close-hue Hard palettes.
   - **`flowcharts`**: Layered directed system DAGs (`LR`/`TB`), branching decision indicators (`◇`), collision-free edge weights, outer skip-arcs, and red `[OFFLINE]` constrained pathfinding.
   - **`floorplans`**: 2D architectural blueprints with quarter-circle door-swing arcs, North compass, scale bar, solid walls vs. green doorways, room areas, and `RESTRICTED` Red Zones.
   - **`ui_screens`**: Full multi-pane SaaS billing dashboards (left sidebar nav, KPI cards, tables, status badges) with planted arithmetic, badge contradiction, visual overlap, and clipped-text QA defects.
2. **Real-World Robustness Perturbation Engine (`src/perturb.py`):**
   - Evaluates models on the exact same tasks across `clean`, `compressed` (aggressive JPEG + downscale simulating Slack/WhatsApp screenshots), and `scan_noise` (tilt, Gaussian blur, low contrast, diagonal watermark, sensor grain) to measure **Robustness Drop ($\Delta$ Accuracy)**.
3. **Engineering-Grade Statistics, Cost Pareto & CI Gating (`src/analyzer.py`):**
   - **95% Wilson Confidence Intervals**, **p50/p95 latency**, estimated **USD cost per 1,000 tasks**, **cost per correct answer**, **baseline regression diffs (`--compare-baseline`)**, and **CI accuracy gates (`--min-accuracy`)**.
4. **Independent Ground-Truth Oracle Audit & SHA-256 Disk Cache (`src/oracle.py`, `src/cache.py`):**
   - Re-verifies every ground-truth answer directly from its saved JSON `scene_graph` (0% generator labeling bugs).
   - Content-addressed response cache makes interrupted runs and re-grading **\$0** for already-completed calls.
5. **YAML Benchmark Suites & Offline Executive HTML Dashboard (`configs/`, `src/reporter.py`):**
   - Version-controlled presets (`configs/quick_smoke.yaml`, `configs/enterprise_benchmark.yaml`) plus standalone `report.html` with inline SVG domain charts, executive findings, and a filterable visual Failure Inspector.

---

## Quick Start

### 1. Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Zero-Config Default Run (\$0 Offline)
```bash
python run_factory.py
```

### 3. Run Preset YAML Benchmark Suites
```bash
# Fast 12-task CI smoke check
python run_factory.py --config configs/quick_smoke.yaml

# Full 72-task robustness benchmark (clean + compressed + scan_noise)
python run_factory.py --config configs/enterprise_benchmark.yaml --output-dir runs/enterprise_v2
```

### 4. Evaluate Real Vision-Language Models (Live API)
Copy `.env.example` to `.env` and set your key (e.g., free `GEMINI_API_KEY` from Google AI Studio):
```bash
cp .env.example .env
python run_factory.py --seed 42 --cache --models gemini:gemini-2.5-flash gemini:gemini-2.5-flash-lite
```
Compare across providers + test real-world robustness:
```bash
python run_factory.py --seed 42 --perturb clean scan_noise --cache \
  --models gemini:gemini-2.5-flash openrouter:qwen/qwen2.5-vl-72b-instruct
```

### 5. CI/CD Regression Gate
```bash
python run_factory.py --seed 42 --compare-baseline runs/seed_42/grades.jsonl --min-accuracy 70
```

### 6. Automated Validation Suite
```bash
pytest -v
```
