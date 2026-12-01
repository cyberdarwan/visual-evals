"""Report and trace generator: JSONL logs, Markdown executive summary, and interactive offline HTML dashboard."""

from __future__ import annotations

import base64
import html
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from PIL import Image

from src.schema import GradeResult, ModelPrediction, SanityCheckResult, VisualTask


def write_jsonl(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def save_run_artifacts(
    output_dir: Path,
    seed: int,
    tasks: Sequence[VisualTask],
    sanity_results: Sequence[SanityCheckResult],
    sanity_summary: dict[str, int],
    oracle_summary: dict[str, int],
    predictions: Sequence[ModelPrediction],
    grades: Sequence[GradeResult],
    analysis: dict[str, Any],
) -> dict[str, Path]:
    """Persist structured JSONL traces, Markdown executive findings, and standalone HTML dashboard."""
    output_dir.mkdir(parents=True, exist_ok=True)

    tasks_path = output_dir / "tasks.jsonl"
    sanity_path = output_dir / "sanity.json"
    preds_path = output_dir / "predictions.jsonl"
    grades_path = output_dir / "grades.jsonl"
    analysis_path = output_dir / "analysis.json"
    md_path = output_dir / "summary.md"
    html_path = output_dir / "report.html"

    write_jsonl(tasks_path, [t.to_dict() for t in tasks])
    sanity_path.write_text(
        json.dumps(
            {"sanity": sanity_summary, "oracle": oracle_summary, "results": [r.to_dict() for r in sanity_results]},
            indent=2,
        ),
        encoding="utf-8",
    )
    write_jsonl(preds_path, [p.to_dict() for p in predictions])
    write_jsonl(grades_path, [g.to_dict() for g in grades])
    analysis_path.write_text(json.dumps(analysis, indent=2), encoding="utf-8")

    md_text = _build_markdown_report(seed, tasks, sanity_summary, oracle_summary, grades, analysis)
    md_path.write_text(md_text, encoding="utf-8")

    html_text = _build_html_report(seed, tasks, sanity_summary, oracle_summary, grades, analysis)
    html_path.write_text(html_text, encoding="utf-8")

    return {
        "tasks": tasks_path,
        "sanity": sanity_path,
        "predictions": preds_path,
        "grades": grades_path,
        "analysis": analysis_path,
        "markdown": md_path,
        "html": html_path,
    }


def _build_markdown_report(
    seed: int,
    tasks: Sequence[VisualTask],
    sanity_summary: dict[str, int],
    oracle_summary: dict[str, int],
    grades: Sequence[GradeResult],
    analysis: dict[str, Any],
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Visual Task Factory — Executive Evaluation Report",
        "",
        f"- **Generated:** {now}",
        f"- **Deterministic Seed:** `{seed}`",
        f"- **Total Tasks Evaluated:** {len(tasks)}",
        f"- **Sanity Gates:** {sanity_summary['passed']}/{sanity_summary['total']} passed",
        f"- **Independent Oracle Ground-Truth Audit:** {oracle_summary['passed']}/{oracle_summary['total']} verified",
        "",
        "## Executive Findings",
        "",
    ]
    for finding in analysis.get("executive_findings", []):
        lines.append(f"- {finding}")

    lines += [
        "",
        "## 1. Model Leaderboard (95% Wilson CI, Cost & Latency)",
        "",
        "| Model | Accuracy (95% CI) | Easy | Medium | Hard | p50 / p95 Latency | Est. Cost / 1K Tasks |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for model_name, stats in analysis["models"].items():
        ov = stats["overall"]
        e = stats["by_difficulty"].get("easy", {}).get("accuracy", "-")
        m = stats["by_difficulty"].get("medium", {}).get("accuracy", "-")
        h = stats["by_difficulty"].get("hard", {}).get("accuracy", "-")
        lines.append(
            f"| `{model_name}` | **{ov['accuracy']}%** ({ov['ci_95_low']}–{ov['ci_95_high']}%) | "
            f"{e}% | {m}% | {h}% | {ov['p50_latency_ms']} / {ov['p95_latency_ms']} ms | ${ov['cost_per_1k_tasks_usd']:.2f} |"
        )

    lines += [
        "",
        "## 2. Accuracy & Deployment Verdict by Visual Domain",
        "",
        "| Model | Charts | Flowcharts | Floor Plans | UI Screens |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for model_name, stats in analysis["models"].items():
        bd = stats["by_domain"]
        dv = stats.get("deployment_verdicts", {})
        row = [f"`{model_name}`"]
        for d in ["charts", "flowcharts", "floorplans", "ui_screens"]:
            if d in bd:
                verdict = dv.get(d, "")
                row.append(f"{bd[d]['accuracy']}% ({verdict})" if verdict else f"{bd[d]['accuracy']}%")
            else:
                row.append("-")
        lines.append("| " + " | ".join(row) + " |")

    # 5-Layer Eval Pyramid Scorecard (Bottom -> Top: Perf -> Format -> Safety -> Accuracy/Process -> Actionable Plan)
    lines += [
        "",
        "## 3. 5-Layer Eval Pyramid Scorecard (Bottom → Top)",
        "",
        "| Model | L1: Tokens/Correct | L2: Format Compliance | L3: Hallucination Rate | L3: Injection Resistance | L4: Step Process Verified | L4: Counterfactual Twins | L4: Blind Control |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for model_name, stats in analysis["models"].items():
        rel = stats.get("reliability", {})
        tpc = f"{rel['tokens_per_correct']}" if rel.get("tokens_per_correct") is not None else "—"
        fc = f"{rel.get('format_compliance_pct', 100.0)}%"
        hr = f"{rel['hallucination_rate_pct']}% (n={rel['unanswerable_total']})" if rel.get("hallucination_rate_pct") is not None else "—"
        ir = f"{rel['injection_resistance_pct']}% (n={rel['injection_total']})" if rel.get("injection_resistance_pct") is not None else "—"
        pv = f"{rel['process_verified_pct']}% (lucky={rel.get('lucky_guesses', 0)})" if rel.get("process_verified_pct") is not None else "—"
        cf = f"{rel['counterfactual_consistency_pct']}% ({rel['counterfactual_pairs']} pairs)" if rel.get("counterfactual_consistency_pct") is not None else "—"
        bc = f"{rel['blind_control_accuracy']}%" if rel.get("blind_control_accuracy") is not None else "—"
        lines.append(f"| `{model_name}` | {tpc} | {fc} | {hr} | {ir} | {pv} | {cf} | {bc} |")

    lines += ["", "## 4. Actionable Engineering Remediation Plan (Pyramid Layer 5)", ""]
    for model_name, stats in analysis["models"].items():
        lines.append(f"### `{model_name}`")
        for act in stats.get("remediation_plan", []):
            lines.append(f"- {act}")
        lines.append("")

    # Perturbation robustness table if >1 perturbation present
    perturbs = sorted({g.perturbation for g in grades})
    if len(perturbs) > 1:
        lines += ["", "## 5. Real-World Robustness Stress Test (Clean vs. Perturbed)", ""]
        header = "| Model | " + " | ".join(perturbs) + " | Max Drop |"
        sep = "| :--- | " + " | ".join(["---:"] * len(perturbs)) + " | ---: |"
        lines += [header, sep]
        for model_name, stats in analysis["models"].items():
            bp = stats.get("by_perturbation", {})
            drops = list(stats.get("robustness_drop", {}).values())
            worst = f"{min(drops):+.1f} pts" if drops else "-"
            vals = [f"{bp[p]['accuracy']}%" if p in bp else "-" for p in perturbs]
            lines.append(f"| `{model_name}` | " + " | ".join(vals) + f" | {worst} |")

    if analysis.get("baseline_diff"):
        bd = analysis["baseline_diff"]
        lines += [
            "",
            "## Baseline Regression Diff",
            "",
            f"- **Baseline:** `{bd['baseline_path']}` ({bd['matched_pairs']} matched pairs)",
            f"- **Accuracy Delta:** {bd['baseline_accuracy']}% → **{bd['current_accuracy']}%** ({bd['delta_accuracy']:+.1f} pts)",
            f"- **Regressions:** {bd['regressions_count']} | **Improvements:** {bd['improvements_count']}",
        ]

    lines += ["", "## Failure Mode Taxonomy", ""]
    if analysis["global_failure_modes"]:
        lines += ["| Failure Mode | Count |", "| :--- | ---: |"]
        for mode, cnt in analysis["global_failure_modes"].items():
            lines.append(f"| `{mode}` | {cnt} |")
    else:
        lines.append("No failures recorded in this run.")

    return "\n".join(lines) + "\n"


def _build_domain_bar_svg(analysis: dict[str, Any]) -> str:
    """Build a crisp, zero-dependency inline SVG bar chart comparing model accuracy across domains."""
    models = list(analysis["models"].keys())
    if not models:
        return ""
    domains = ["charts", "flowcharts", "floorplans", "ui_screens"]
    labels = {"charts": "Charts", "flowcharts": "Flowcharts", "floorplans": "Floor Plans", "ui_screens": "UI Screens"}
    colors = ["#2563EB", "#0D9488", "#D97706", "#7C3AED", "#E11D48"]

    W, H = 720, 260
    pad_l, pad_r, pad_t, pad_b = 48, 20, 34, 48
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b
    group_w = plot_w / len(domains)
    bar_w = min(38.0, (group_w * 0.72) / max(1, len(models)))

    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:{W}px;display:block;">']
    # Horizontal gridlines
    for pct in (0, 25, 50, 75, 100):
        y = pad_t + plot_h * (1.0 - pct / 100.0)
        parts.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{W - pad_r}" y2="{y:.1f}" stroke="#e2e8f0" stroke-dasharray="3,3" />')
        parts.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#64748b">{pct}%</text>')

    # Bars
    for d_i, d in enumerate(domains):
        gx = pad_l + d_i * group_w + group_w / 2
        total_bw = bar_w * len(models) + 4 * (len(models) - 1)
        start_x = gx - total_bw / 2
        for m_i, m in enumerate(models):
            acc = analysis["models"][m]["by_domain"].get(d, {}).get("accuracy", 0.0)
            bh = plot_h * (acc / 100.0)
            bx = start_x + m_i * (bar_w + 4)
            by = pad_t + plot_h - bh
            col = colors[m_i % len(colors)]
            parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{col}" />')
            parts.append(f'<text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#1e293b">{acc:.0f}%</text>')
        parts.append(f'<text x="{gx:.1f}" y="{H - 18}" text-anchor="middle" font-size="12" font-weight="600" fill="#0f172a">{labels[d]}</text>')

    # Legend
    lx = pad_l
    for m_i, m in enumerate(models):
        col = colors[m_i % len(colors)]
        parts.append(f'<rect x="{lx}" y="8" width="12" height="12" rx="3" fill="{col}" />')
        parts.append(f'<text x="{lx + 17}" y="18" font-size="11.5" font-weight="600" fill="#334155">{html.escape(m)}</text>')
        lx += max(120, len(m) * 7 + 36)

    parts.append("</svg>")
    return "\n".join(parts)


def _encode_report_image(path: Path, max_width: int = 760, quality: int = 72) -> tuple[str, str]:
    """Encode a task image as a compact JPEG thumbnail (max 760px wide) so 100-task HTML reports stay <10 MB."""
    if not path.exists():
        return "image/png", ""
    try:
        with Image.open(path) as im:
            rgb = im.convert("RGB")
            if rgb.width > max_width:
                new_h = max(1, int(round(rgb.height * (max_width / rgb.width))))
                rgb = rgb.resize((max_width, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=quality, optimize=True)
            return "image/jpeg", base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return "image/png", base64.b64encode(path.read_bytes()).decode("ascii")


def _build_html_report(
    seed: int,
    tasks: Sequence[VisualTask],
    sanity_summary: dict[str, int],
    oracle_summary: dict[str, int],
    grades: Sequence[GradeResult],
    analysis: dict[str, Any],
) -> str:
    grades_by_task: dict[str, list[GradeResult]] = {}
    for g in grades:
        grades_by_task.setdefault(g.task_id, []).append(g)

    lb_rows = []
    for model_name, stats in analysis["models"].items():
        ov = stats["overall"]
        bf = stats["by_difficulty"]
        drops = list(stats.get("robustness_drop", {}).values())
        rob_str = f"{min(drops):+.1f} pts" if drops else "Clean only"
        lb_rows.append(
            f"""
            <tr>
              <td><strong>{html.escape(model_name)}</strong></td>
              <td><span class="pill pill-blue">{ov['accuracy']}%</span> <span class="ci">({ov['ci_95_low']}–{ov['ci_95_high']}%)</span></td>
              <td>{bf.get('easy', {}).get('accuracy', '-')}%</td>
              <td>{bf.get('medium', {}).get('accuracy', '-')}%</td>
              <td>{bf.get('hard', {}).get('accuracy', '-')}%</td>
              <td>{ov['p50_latency_ms']} / {ov['p95_latency_ms']} ms</td>
              <td>${ov['cost_per_1k_tasks_usd']:.2f}</td>
              <td>{html.escape(rob_str)}</td>
            </tr>
            """
        )

    findings_li = "".join(f"<li>{html.escape(f)}</li>" for f in analysis.get("executive_findings", []))
    fm_items = [
        f'<div class="fm-chip"><span>{html.escape(mode)}</span><strong>{cnt}</strong></div>'
        for mode, cnt in analysis["global_failure_modes"].items()
    ]
    svg_chart = _build_domain_bar_svg(analysis)

    baseline_html = ""
    if analysis.get("baseline_diff"):
        bd = analysis["baseline_diff"]
        baseline_html = f"""
        <section>
          <h2>Baseline Regression Diff</h2>
          <p>Matched <strong>{bd['matched_pairs']}</strong> pairs vs <code>{html.escape(bd['baseline_path'])}</code>:
          <strong>{bd['baseline_accuracy']}% → {bd['current_accuracy']}%</strong> ({bd['delta_accuracy']:+.1f} pts) ·
          Regressions: <strong style="color:#dc2626">{bd['regressions_count']}</strong> ·
          Improvements: <strong style="color:#16a34a">{bd['improvements_count']}</strong></p>
        </section>
        """

    perturbs = sorted({t.perturbation for t in tasks})
    perturb_opts = "".join(f'<option value="{html.escape(p)}">{html.escape(p)}</option>' for p in perturbs)

    cards = []
    for t in tasks:
        img_mime, img_b64 = _encode_report_image(Path(t.image_path))
        t_grades = grades_by_task.get(t.task_id, [])
        any_fail = any(not g.is_correct for g in t_grades)
        grade_rows = []
        for g in t_grades:
            cls = "pass" if g.is_correct else "fail"
            badge = "PASS" if g.is_correct else f"FAIL · {g.failure_mode}"
            grade_rows.append(
                f"""
                <div class="grade-row {cls}">
                  <span class="mname">{html.escape(g.model_name)}</span>
                  <span class="mpred">Pred: <code>{html.escape(g.parsed_answer or '—')}</code></span>
                  <span class="mstatus">{html.escape(badge)}</span>
                </div>
                """
            )
        cards.append(
            f"""
            <article class="task-card" data-domain="{html.escape(t.domain)}" data-difficulty="{html.escape(t.difficulty)}" data-perturb="{html.escape(t.perturbation)}" data-failed="{'true' if any_fail else 'false'}">
              <div class="card-head">
                <span class="tag tag-domain">{html.escape(t.domain)}</span>
                <span class="tag tag-{html.escape(t.difficulty)}">{html.escape(t.difficulty.upper())}</span>
                <span class="tag tag-perturb">{html.escape(t.perturbation)}</span>
                <span class="tag tag-muted">{html.escape(t.variant)}</span>
              </div>
              <div class="img-wrap">
                <img src="data:{img_mime};base64,{img_b64}" alt="{html.escape(t.task_id)}" loading="lazy" />
              </div>
              <div class="card-body">
                <div class="task-id">{html.escape(t.task_id)} · <em>{html.escape(t.reasoning_skill)}</em></div>
                <p class="question">{html.escape(t.question)}</p>
                <div class="gt-box">Ground Truth: <strong><code>{html.escape(t.ground_truth)}</code></strong></div>
                <div class="grades">{''.join(grade_rows)}</div>
              </div>
            </article>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Visual Task Factory — Executive Report (Seed {seed})</title>
  <style>
    :root {{
      --bg: #f8fafc; --card: #ffffff; --fg: #0f172a; --muted: #64748b;
      --border: #e2e8f0; --blue: #2563eb; --green: #16a34a; --red: #dc2626;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--fg); line-height: 1.5; }}
    header {{ background: linear-gradient(135deg, #0f172a, #1e3a8a); color: #fff; padding: 28px 36px; }}
    header h1 {{ margin: 0 0 6px; font-size: 25px; }}
    header p {{ margin: 0; color: #cbd5e1; font-size: 14px; }}
    main {{ max-width: 1400px; margin: 24px auto; padding: 0 24px 48px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin-bottom: 22px; }}
    .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 15px 18px; }}
    .kpi .lbl {{ font-size: 11.5px; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); }}
    .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 4px; }}
    section {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 20px 24px; margin-bottom: 22px; }}
    h2 {{ margin: 0 0 12px; font-size: 17.5px; }}
    .findings {{ margin: 0; padding-left: 20px; font-size: 14px; color: #1e293b; }}
    .findings li {{ margin-bottom: 6px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
    th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; }}
    th {{ background: #f1f5f9; font-weight: 600; color: #334155; }}
    .pill {{ display: inline-block; padding: 3px 9px; border-radius: 999px; font-weight: 600; font-size: 12.5px; }}
    .pill-blue {{ background: #dbeafe; color: #1e40af; }}
    .ci {{ color: var(--muted); font-size: 12px; }}
    .fm-wrap {{ display: flex; flex-wrap: wrap; gap: 10px; }}
    .fm-chip {{ background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; padding: 6px 12px; border-radius: 8px; display: flex; gap: 10px; font-size: 13px; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; align-items: center; }}
    .filters select, .filters label {{ font-size: 13.5px; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--border); background: #fff; }}
    .gallery {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(410px, 1fr)); gap: 20px; }}
    .task-card {{ border: 1px solid var(--border); border-radius: 12px; overflow: hidden; background: #fff; display: flex; flex-direction: column; }}
    .card-head {{ padding: 10px 14px; background: #f8fafc; border-bottom: 1px solid var(--border); display: flex; gap: 6px; flex-wrap: wrap; }}
    .tag {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; }}
    .tag-domain {{ background: #e0e7ff; color: #3730a3; }}
    .tag-easy {{ background: #dcfce7; color: #166534; }}
    .tag-medium {{ background: #fef3c7; color: #92400e; }}
    .tag-hard {{ background: #fee2e2; color: #991b1b; }}
    .tag-perturb {{ background: #f3e8ff; color: #6b21a8; }}
    .tag-muted {{ background: #f1f5f9; color: #475569; font-weight: 500; }}
    .img-wrap {{ background: #fff; padding: 10px; border-bottom: 1px solid var(--border); text-align: center; }}
    .img-wrap img {{ max-width: 100%; height: auto; border-radius: 6px; }}
    .card-body {{ padding: 14px; font-size: 13.5px; display: flex; flex-direction: column; gap: 8px; }}
    .task-id {{ font-size: 12px; color: var(--muted); }}
    .question {{ margin: 0; font-weight: 500; white-space: pre-line; }}
    .gt-box {{ background: #f0fdf4; border: 1px solid #bbf7d0; padding: 6px 10px; border-radius: 8px; color: #166534; }}
    .grade-row {{ display: flex; justify-content: space-between; gap: 8px; padding: 6px 10px; border-radius: 6px; font-size: 12.5px; margin-top: 4px; }}
    .grade-row.pass {{ background: #ecfdf5; color: #065f46; }}
    .grade-row.fail {{ background: #fef2f2; color: #991b1b; }}
    .mname {{ font-weight: 600; }}
  </style>
</head>
<body>
  <header>
    <h1>Visual Task Factory — Executive VLM Benchmark &amp; Failure Report</h1>
    <p>Deterministic Seed: <strong>{seed}</strong> · 4 Enterprise Visual Domains · Independent Oracle Verified</p>
  </header>
  <main>
    <div class="kpi-grid">
      <div class="kpi"><div class="lbl">Evaluated Tasks</div><div class="val">{len(tasks)}</div></div>
      <div class="kpi"><div class="lbl">Sanity Gates</div><div class="val">{sanity_summary['passed']}/{sanity_summary['total']}</div></div>
      <div class="kpi"><div class="lbl">Oracle GT Audit</div><div class="val">{oracle_summary['passed']}/{oracle_summary['total']}</div></div>
      <div class="kpi"><div class="lbl">Models Compared</div><div class="val">{len(analysis['models'])}</div></div>
      <div class="kpi"><div class="lbl">Total Graded Calls</div><div class="val">{analysis['total_evaluations']}</div></div>
    </div>

    <section>
      <h2>Executive Findings</h2>
      <ul class="findings">{findings_li}</ul>
    </section>

    <section>
      <h2>Model Leaderboard (95% Wilson CI, Cost &amp; Latency)</h2>
      <div style="overflow-x:auto;">
        <table>
          <thead>
            <tr>
              <th>Model</th><th>Accuracy (95% CI)</th><th>Easy</th><th>Medium</th><th>Hard</th>
              <th>p50 / p95 Latency</th><th>Est. Cost / 1K</th><th>Robustness Δ</th>
            </tr>
          </thead>
          <tbody>{''.join(lb_rows)}</tbody>
        </table>
      </div>
    </section>

    <section>
      <h2>Domain Accuracy Comparison</h2>
      {svg_chart}
    </section>

    {baseline_html}

    <section>
      <h2>Failure Mode Taxonomy</h2>
      <div class="fm-wrap">{''.join(fm_items) or '<span>No failures recorded.</span>'}</div>
    </section>

    <section>
      <h2>Interactive Visual Task &amp; Failure Inspector</h2>
      <div class="filters">
        <select id="fDomain">
          <option value="all">All Domains</option>
          <option value="charts">Charts</option>
          <option value="flowcharts">Flowcharts</option>
          <option value="floorplans">Floor Plans</option>
          <option value="ui_screens">UI Screens</option>
        </select>
        <select id="fDiff">
          <option value="all">All Difficulties</option>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
        <select id="fPerturb">
          <option value="all">All Perturbations</option>
          {perturb_opts}
        </select>
        <label><input type="checkbox" id="fOnlyFail" /> Show failures only</label>
      </div>
      <div class="gallery" id="gallery">{''.join(cards)}</div>
    </section>
  </main>
  <script>
    const dSel = document.getElementById('fDomain');
    const diffSel = document.getElementById('fDiff');
    const pSel = document.getElementById('fPerturb');
    const onlyFail = document.getElementById('fOnlyFail');
    function applyFilters() {{
      const d = dSel.value, df = diffSel.value, p = pSel.value, f = onlyFail.checked;
      document.querySelectorAll('.task-card').forEach(c => {{
        const okD = d === 'all' || c.dataset.domain === d;
        const okDf = df === 'all' || c.dataset.difficulty === df;
        const okP = p === 'all' || c.dataset.perturb === p;
        const okF = !f || c.dataset.failed === 'true';
        c.style.display = (okD && okDf && okP && okF) ? '' : 'none';
      }});
    }}
    dSel.onchange = diffSel.onchange = pSel.onchange = onlyFail.onchange = applyFilters;
  </script>
</body>
</html>
"""
