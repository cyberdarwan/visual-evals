"""Domain 1: Business & Financial Charts generator with rich visual and question variation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.domains.base import DomainGenerator, register_domain
from src.schema import Difficulty, VisualTask

SCENARIOS = [
    {
        "title": "Quarterly Regional Revenue",
        "unit": "$K",
        "entity_label": "region",
        "entities": ["North", "South", "East", "West", "Central", "APAC"],
        "periods": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"],
    },
    {
        "title": "SaaS Product Line ARR",
        "unit": "$K",
        "entity_label": "product",
        "entities": ["Core", "Analytics", "Security", "CloudOps", "Mobile", "AI Suite"],
        "periods": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    },
    {
        "title": "Department Cloud Spend",
        "unit": "$K",
        "entity_label": "department",
        "entities": ["Platform", "DataEng", "Payments", "Search", "Infra", "Support"],
        "periods": ["W1", "W2", "W3", "W4", "W5", "W6"],
    },
    {
        "title": "Enterprise Unit Shipments",
        "unit": "units",
        "entity_label": "division",
        "entities": ["Alpha", "Beta", "Gamma", "Delta", "Omega", "Prime"],
        "periods": ["2021", "2022", "2023", "2024", "2025", "2026"],
    },
]

THEMES = [
    {"name": "corporate_light", "bg": "#FFFFFF", "ax_bg": "#F8FAFC", "fg": "#0F172A", "grid": "#CBD5E1"},
    {"name": "warm_report", "bg": "#FFFDF9", "ax_bg": "#FAF5EE", "fg": "#1C1917", "grid": "#D6D3D1"},
    {"name": "slate_clean", "bg": "#F1F5F9", "ax_bg": "#FFFFFF", "fg": "#1E293B", "grid": "#CBD5E1"},
    {"name": "executive_dark", "bg": "#0F172A", "ax_bg": "#1E293B", "fg": "#F8FAFC", "grid": "#475569"},
]

PALETTES_DISTINCT = [
    ["#2563EB", "#DC2626", "#16A34A", "#D97706", "#7C3AED", "#0891B2"],
    ["#0D9488", "#E11D48", "#4F46E5", "#CA8A04", "#9333EA", "#EA580C"],
    ["#1D4ED8", "#059669", "#B91C1C", "#7E22CE", "#0284C7", "#B45309"],
]

PALETTES_CLOSE_HUE = [
    ["#1E3A8A", "#2563EB", "#60A5FA", "#0284C7", "#38BDF8", "#1D4ED8"],
    ["#14532D", "#15803D", "#22C55E", "#0F766E", "#14B8A6", "#65A30D"],
    ["#7F1D1D", "#B91C1C", "#EF4444", "#C2410C", "#F97316", "#DB2777"],
]


@register_domain
class FinancialChartsGenerator(DomainGenerator):
    domain_name = "charts"
    display_name = "Business & Financial Charts"
    description = "Multi-series bar, line, stacked, and horizontal charts testing visual reading and multi-step arithmetic."

    def generate(
        self,
        seed: int,
        difficulty: Difficulty,
        output_dir: Path,
        task_index: int = 0,
    ) -> VisualTask:
        rng = self.make_rng(seed, self.domain_name, difficulty, task_index)
        task_id = self.make_task_id(self.domain_name, difficulty, seed, task_index)
        output_dir.mkdir(parents=True, exist_ok=True)
        image_path = output_dir / f"{task_id}.png"

        scenario = rng.choice(SCENARIOS)
        theme = rng.choice(THEMES)

        # Adversarial & multi-panel variants on Medium/Hard
        if difficulty == "hard" and (task_index % 3 == 2):
            return self._generate_misleading_truncated_chart(rng, seed, difficulty, task_id, image_path, scenario, theme)
        if difficulty in {"medium", "hard"} and (task_index % 2 == 1):
            return self._generate_dual_panel_report(rng, seed, difficulty, task_id, image_path, theme)

        if difficulty == "easy":
            n_series = rng.choice([2, 3])
            n_periods = 4
            chart_type = rng.choice(["grouped_bar", "multi_line", "horizontal_bar"])
            show_labels = True
            palette = rng.choice(PALETTES_DISTINCT)
            step = 5
        elif difficulty == "medium":
            n_series = rng.choice([3, 4])
            n_periods = 5
            chart_type = rng.choice(["grouped_bar", "multi_line", "stacked_bar"])
            show_labels = chart_type == "stacked_bar" or rng.random() < 0.35
            palette = rng.choice(PALETTES_DISTINCT)
            step = 10
        else:
            n_series = 5
            n_periods = 6
            chart_type = rng.choice(["grouped_bar", "multi_line", "stacked_bar"])
            show_labels = False
            palette = rng.choice(PALETTES_CLOSE_HUE if rng.random() < 0.65 else PALETTES_DISTINCT)
            step = 10

        series_names = rng.sample(scenario["entities"], n_series)
        periods = scenario["periods"][:n_periods]

        # Generate clean integer values on a grid step so ground truth is unambiguous
        data: dict[str, list[int]] = {}
        for name in series_names:
            base = rng.randint(3, 10) * step
            vals = []
            for _ in periods:
                delta = rng.randint(-3, 5) * step
                val = max(step * 2, min(step * 18, base + delta))
                vals.append(val)
                base = val
            data[name] = vals

        # Optional SLA / Target threshold line on non-stacked medium/hard charts
        target_line: int | None = None
        if chart_type in {"grouped_bar", "multi_line"} and difficulty in {"medium", "hard"}:
            all_vals = [v for vals in data.values() for v in vals]
            mid = int(round(float(np.median(all_vals)) / step)) * step
            target_line = max(step * 3, mid)

        # Pick question template & ensure strict uniqueness for argmax/argmin questions
        q_info = self._build_question(
            rng=rng,
            difficulty=difficulty,
            chart_type=chart_type,
            scenario=scenario,
            series_names=series_names,
            periods=periods,
            data=data,
            show_labels=show_labels,
            step=step,
            target_line=target_line,
        )

        self._render_chart(
            image_path=image_path,
            chart_type=chart_type,
            theme=theme,
            palette=palette,
            title=f"{scenario['title']} ({scenario['unit']})",
            unit=scenario["unit"],
            series_names=series_names,
            periods=periods,
            data=data,
            show_labels=show_labels,
            step=step,
            target_line=target_line,
        )

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"{chart_type}:{q_info['q_type']}",
            reasoning_skill=q_info["skill"],
            image_path=str(image_path),
            question=q_info["question"],
            answer_type=q_info["answer_type"],
            ground_truth=str(q_info["ground_truth"]),
            answer_format_hint=q_info["format_hint"],
            numeric_tolerance=q_info["tolerance"],
            choices=q_info.get("choices", []),
            scene_graph={
                "chart_type": chart_type,
                "theme": theme["name"],
                "title": scenario["title"],
                "unit": scenario["unit"],
                "periods": periods,
                "series": data,
                "show_labels": show_labels,
                "target_line": target_line,
                "target_question_series": q_info.get("target_question_series"),
            },
            metadata={
                "n_series": n_series,
                "n_periods": n_periods,
                "palette_type": "close_hue" if palette in PALETTES_CLOSE_HUE else "distinct",
                "has_target_line": target_line is not None,
            },
        )

    def _generate_dual_panel_report(
        self,
        rng: Any,
        seed: int,
        difficulty: Difficulty,
        task_id: str,
        image_path: Path,
        theme: dict[str, str],
    ) -> VisualTask:
        """Render a 2-panel executive brief (Top: Revenue bars, Bottom: Operating Margin % line)."""
        periods = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"] if difficulty == "hard" else ["Q1", "Q2", "Q3", "Q4", "Q5"]
        revs = [rng.randint(8, 28) * 10 for _ in periods]
        margins = [rng.randint(12, 38) for _ in periods]

        # Guarantee a strict unique peak revenue period
        peak_idx = max(range(len(periods)), key=lambda i: revs[i])
        for i in range(len(periods)):
            if i != peak_idx and revs[i] >= revs[peak_idx] - 10:
                revs[peak_idx] += 30

        # Also guarantee unique min revenue period for question variety
        min_idx = min(range(len(periods)), key=lambda i: revs[i])
        for i in range(len(periods)):
            if i != min_idx and revs[i] <= revs[min_idx] + 10:
                revs[min_idx] = max(20, revs[min_idx] - 20)

        ask_peak = rng.choice([True, False])
        target_idx = peak_idx if ask_peak else min_idx
        target_word = "HIGHEST" if ask_peak else "LOWEST"
        gt_margin = margins[target_idx]

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.8, 7.9), dpi=160, sharex=True, gridspec_kw={"height_ratios": [1.15, 1.0]})
        fig.patch.set_facecolor(theme["bg"])
        fig.text(0.015, 0.985, "FY26 EXECUTIVE ANALYST BRIEF  |  SOURCE: INTERNAL ERP", fontsize=8.5, fontweight="bold", color="#64748B", va="top")
        x = np.arange(len(periods))

        # Top panel: Revenue bars + shaded migration event window
        ax1.set_facecolor(theme["ax_bg"])
        ax1.axvspan(1.6, 3.4, color="#E0E7FF", alpha=0.35, zorder=1)
        ax1.text(2.5, max(revs) * 1.04, "Cloud Migration Window", ha="center", va="bottom", fontsize=8.0, style="italic", color="#4338CA")
        bars = ax1.bar(x, revs, width=0.52, color="#2563EB", zorder=3)
        if difficulty == "medium":
            for b in bars:
                h = int(b.get_height())
                ax1.text(b.get_x() + b.get_width() / 2, h + 4, f"${h}K", ha="center", va="bottom", fontsize=9, fontweight="bold", color=theme["fg"])
        ax1.set_ylim(0, max(revs) * 1.18)
        ax1.set_ylabel("Revenue ($K)", color=theme["fg"], fontsize=10.5, fontweight="bold")
        ax1.set_title("Quarterly Revenue & Operating Margin Brief", color=theme["fg"], fontsize=13.5, fontweight="bold", pad=16)
        ax1.yaxis.grid(True, linestyle="--", alpha=0.6, color=theme["grid"], zorder=0)
        ax1.tick_params(colors=theme["fg"])
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        # Bottom panel: Operating Margin % line (unlabeled on Hard with crisp 5% gridlines!)
        ax2.set_facecolor(theme["ax_bg"])
        ax2.axvspan(1.6, 3.4, color="#E0E7FF", alpha=0.35, zorder=1)
        if difficulty == "hard":
            # Snap margins to exact multiples of 5% so unlabeled axis reading is 100% unambiguous
            margins = [int(round(m / 5.0)) * 5 for m in margins]
            gt_margin = margins[target_idx]
        ax2.plot(x, margins, marker="o", linewidth=2.6, markersize=8, color="#0D9488", zorder=4)
        if difficulty != "hard":
            for i, m in enumerate(margins):
                ax2.annotate(f"{m}%", (x[i], m), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=9.2, fontweight="bold", color=theme["fg"])
        ax2.set_xticks(x)
        ax2.set_xticklabels(periods, color=theme["fg"], fontsize=10.5, fontweight="bold")
        ax2.set_ylabel("Operating Margin (%)", color=theme["fg"], fontsize=10.5, fontweight="bold")
        ax2.set_yticks(range(0, max(margins) + 15, 5))
        ax2.set_ylim(0, max(margins) + 10)
        ax2.yaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)
        ax2.tick_params(colors=theme["fg"])
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)

        plt.tight_layout(rect=[0, 0, 1, 0.96])
        fig.savefig(image_path, dpi=160, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"dual_panel:cross_panel_{target_word.lower()}_margin",
            reasoning_skill="cross_panel_visual_join",
            image_path=str(image_path),
            question=(
                f"Look at BOTH charts. In the quarter with the {target_word} Revenue (top chart), "
                f"what was the Operating Margin (%) shown in the bottom chart?"
            ),
            answer_type="integer",
            ground_truth=str(gt_margin),
            answer_format_hint="Respond with a single integer percentage value (without the % sign).",
            numeric_tolerance=0.0 if difficulty != "hard" else 2.0,
            choices=[],
            scene_graph={
                "chart_type": "dual_panel",
                "theme": theme["name"],
                "periods": periods,
                "revenue": revs,
                "margin_pct": margins,
                "target_mode": target_word.lower(),
            },
            metadata={"n_panels": 2, "n_periods": len(periods), "unlabeled_bottom": difficulty == "hard"},
            probe_type="chained",
        )

    def _generate_misleading_truncated_chart(
        self,
        rng: Any,
        seed: int,
        difficulty: Difficulty,
        task_id: str,
        image_path: Path,
        scenario: dict[str, Any],
        theme: dict[str, str],
    ) -> VisualTask:
        """Adversarial deceptive chart: truncated non-zero y-axis testing visual-illusion resistance."""
        periods = scenario["periods"][:5]
        floor_y = rng.choice([100, 120, 150])
        vals = [floor_y + rng.choice([10, 15, 20, 25, 30, 35, 40]) for _ in periods]
        # Guarantee two distinct comparison periods
        p1, p2 = 0, len(periods) - 1
        if vals[p1] == vals[p2]:
            vals[p2] += 15
        diff_true = abs(vals[p2] - vals[p1])

        fig, ax = plt.subplots(figsize=(10.5, 6.4), dpi=160)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["ax_bg"])
        fig.text(0.015, 0.985, "EXECUTIVE PRESENTATION DECK  |  NOTE: CHECK Y-AXIS SCALE", fontsize=8.5, fontweight="bold", color="#64748B", va="top")

        x = np.arange(len(periods))
        ax.bar(x, vals, width=0.52, color="#2563EB", zorder=3)
        ax.set_ylim(floor_y, max(vals) + 10)  # Deliberate truncated non-zero y-axis!
        ax.set_yticks(range(floor_y, max(vals) + 11, 5))
        ax.set_xticks(x)
        ax.set_xticklabels(periods, color=theme["fg"], fontsize=10.5, fontweight="bold")
        ax.set_ylabel(scenario["unit"], color=theme["fg"], fontsize=11, fontweight="bold")
        ax.set_title(f"{scenario['title']} — Headline Growth View", color=theme["fg"], fontsize=13.5, fontweight="bold", pad=16)
        ax.yaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)
        ax.tick_params(colors=theme["fg"])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        plt.tight_layout(rect=[0, 0, 1, 0.95])
        fig.savefig(image_path, dpi=160, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant="truncated_axis:misleading_diff",
            reasoning_skill="illusion_resistant_axis_reading",
            image_path=str(image_path),
            question=(
                f"Carefully check the y-axis scale. What is the TRUE absolute difference ({scenario['unit']}) "
                f"between {periods[p2]} and {periods[p1]}?"
            ),
            answer_type="integer",
            ground_truth=str(diff_true),
            answer_format_hint="Respond with a single integer (no units).",
            numeric_tolerance=2.0,
            choices=[],
            scene_graph={
                "chart_type": "truncated_bar",
                "theme": theme["name"],
                "y_axis_floor": floor_y,
                "periods": periods,
                "values": vals,
                "p1": p1,
                "p2": p2,
            },
            metadata={"truncated_y_floor": floor_y},
            probe_type="misleading",
        )

    def _build_question(
        self,
        rng: Any,
        difficulty: Difficulty,
        chart_type: str,
        scenario: dict[str, Any],
        series_names: list[str],
        periods: list[str],
        data: dict[str, list[int]],
        show_labels: bool,
        step: int,
        target_line: int | None = None,
    ) -> dict[str, Any]:
        unit = scenario["unit"]
        entity_label = scenario["entity_label"]
        tol = 0.0 if show_labels else float(step // 2)

        if difficulty == "easy":
            q_type = rng.choice(["direct_lookup", "max_in_period", "min_period_for_series"])
            if q_type == "direct_lookup":
                s = rng.choice(series_names)
                p_idx = rng.randrange(len(periods))
                val = data[s][p_idx]
                return {
                    "q_type": q_type,
                    "skill": "visual_value_extraction",
                    "question": f"According to the chart, what is the value ({unit}) for {s} in {periods[p_idx]}?",
                    "answer_type": "integer",
                    "ground_truth": val,
                    "format_hint": "Respond with a single integer (no units).",
                    "tolerance": tol,
                }
            if q_type == "max_in_period":
                p_idx = rng.randrange(len(periods))
                self._break_ties_in_period(data, series_names, p_idx, step, find_max=True)
                winner = max(series_names, key=lambda s: data[s][p_idx])
                return {
                    "q_type": q_type,
                    "skill": "visual_comparison",
                    "question": f"Which {entity_label} had the highest value in {periods[p_idx]}?",
                    "answer_type": "choice",
                    "ground_truth": winner,
                    "choices": list(series_names),
                    "format_hint": f"Respond with the exact {entity_label} name only: {', '.join(series_names)}.",
                    "tolerance": 0.0,
                }
            s = rng.choice(series_names)
            self._break_ties_in_series(data[s], step, find_max=False)
            min_idx = min(range(len(periods)), key=lambda i: data[s][i])
            return {
                "q_type": "min_period_for_series",
                "skill": "visual_comparison",
                "question": f"In which period did {s} record its lowest value?",
                "answer_type": "choice",
                "ground_truth": periods[min_idx],
                "choices": list(periods),
                "format_hint": f"Respond with the exact period label only: {', '.join(periods)}.",
                "tolerance": 0.0,
            }

        if difficulty == "medium":
            choices_q = ["period_sum_two", "period_diff_two", "period_total_all"]
            if target_line is not None:
                choices_q.append("above_target_count")
            q_type = rng.choice(choices_q)
            if q_type == "above_target_count" and target_line is not None:
                s = rng.choice(series_names)
                # Avoid exact boundary ties with target_line so visual judgment is unambiguous
                for i, v in enumerate(data[s]):
                    if v == target_line:
                        data[s][i] = v + step
                count = sum(1 for v in data[s] if v > target_line)
                return {
                    "q_type": q_type,
                    "skill": "threshold_reference_counting",
                    "question": f"How many periods did {s} finish STRICTLY ABOVE the dashed Target line ({target_line} {unit})?",
                    "answer_type": "integer",
                    "ground_truth": count,
                    "format_hint": "Respond with a single integer.",
                    "tolerance": 0.0,
                    "target_question_series": s,
                }
            p_idx = rng.randrange(len(periods))
            if q_type == "period_total_all" or chart_type == "stacked_bar":
                total = sum(data[s][p_idx] for s in series_names)
                return {
                    "q_type": "period_total_all",
                    "skill": "multi_step_visual_math",
                    "question": f"What is the combined total ({unit}) across ALL {entity_label}s in {periods[p_idx]}?",
                    "answer_type": "integer",
                    "ground_truth": total,
                    "format_hint": "Respond with a single integer (no units).",
                    "tolerance": float(step) if not show_labels else 0.0,
                }
            s1, s2 = rng.sample(series_names, 2)
            if q_type == "period_sum_two":
                ans = data[s1][p_idx] + data[s2][p_idx]
                return {
                    "q_type": q_type,
                    "skill": "multi_step_visual_math",
                    "question": f"What is the sum ({unit}) of {s1} and {s2} in {periods[p_idx]}?",
                    "answer_type": "integer",
                    "ground_truth": ans,
                    "format_hint": "Respond with a single integer (no units).",
                    "tolerance": float(step) if not show_labels else 0.0,
                }
            ans = abs(data[s1][p_idx] - data[s2][p_idx])
            return {
                "q_type": "period_diff_two",
                "skill": "multi_step_visual_math",
                "question": f"What is the absolute difference ({unit}) between {s1} and {s2} in {periods[p_idx]}?",
                "answer_type": "integer",
                "ground_truth": ans,
                "format_hint": "Respond with a single non-negative integer (no units).",
                "tolerance": float(step) if not show_labels else 0.0,
            }

        # Hard tier: multi-period trend/growth, widest gap, or highest cumulative total
        q_type = rng.choice(["largest_net_growth", "widest_gap_period", "highest_cumulative"])
        if q_type == "largest_net_growth":
            growths = {s: data[s][-1] - data[s][0] for s in series_names}
            best = max(series_names, key=lambda s: growths[s])
            # Guarantee unique strict winner by >= 2*step
            for s in series_names:
                if s != best and growths[s] >= growths[best] - step:
                    data[best][-1] += 2 * step
                    growths[best] = data[best][-1] - data[best][0]
            return {
                "q_type": q_type,
                "skill": "trend_and_growth_reasoning",
                "question": f"Which {entity_label} had the largest net increase from {periods[0]} to {periods[-1]}?",
                "answer_type": "choice",
                "ground_truth": best,
                "choices": list(series_names),
                "format_hint": f"Respond with the exact {entity_label} name only: {', '.join(series_names)}.",
                "tolerance": 0.0,
            }
        if q_type == "widest_gap_period":
            s1, s2 = rng.sample(series_names, 2)
            gaps = [abs(data[s1][i] - data[s2][i]) for i in range(len(periods))]
            best_i = max(range(len(periods)), key=lambda i: gaps[i])
            # Guarantee strict gap separation
            second_best = max(g for i, g in enumerate(gaps) if i != best_i)
            if gaps[best_i] <= second_best + step:
                if data[s1][best_i] >= data[s2][best_i]:
                    data[s1][best_i] += 2 * step
                else:
                    data[s2][best_i] += 2 * step
            return {
                "q_type": q_type,
                "skill": "cross_series_gap_analysis",
                "question": f"In which period was the gap between {s1} and {s2} the largest?",
                "answer_type": "choice",
                "ground_truth": periods[best_i],
                "choices": list(periods),
                "format_hint": f"Respond with the exact period label only: {', '.join(periods)}.",
                "tolerance": 0.0,
            }
        totals = {s: sum(data[s]) for s in series_names}
        best = max(series_names, key=lambda s: totals[s])
        second = max(totals[s] for s in series_names if s != best)
        if totals[best] <= second + 2 * step:
            data[best][-1] += 3 * step
        return {
            "q_type": "highest_cumulative",
            "skill": "multi_period_aggregation",
            "question": f"Across all shown periods ({periods[0]} through {periods[-1]}), which {entity_label} has the highest cumulative total?",
            "answer_type": "choice",
            "ground_truth": best,
            "choices": list(series_names),
            "format_hint": f"Respond with the exact {entity_label} name only: {', '.join(series_names)}.",
            "tolerance": 0.0,
        }

    @staticmethod
    def _break_ties_in_period(
        data: dict[str, list[int]], series_names: list[str], p_idx: int, step: int, find_max: bool
    ) -> None:
        vals = [data[s][p_idx] for s in series_names]
        target = max(vals) if find_max else min(vals)
        winners = [s for s in series_names if data[s][p_idx] == target]
        if len(winners) > 1:
            data[winners[0]][p_idx] += 2 * step if find_max else -step

    @staticmethod
    def _break_ties_in_series(vals: list[int], step: int, find_max: bool) -> None:
        target = max(vals) if find_max else min(vals)
        indices = [i for i, v in enumerate(vals) if v == target]
        if len(indices) > 1:
            idx = indices[0]
            vals[idx] = vals[idx] + 2 * step if find_max else max(step, vals[idx] - step)

    def _render_chart(
        self,
        image_path: Path,
        chart_type: str,
        theme: dict[str, str],
        palette: list[str],
        title: str,
        unit: str,
        series_names: list[str],
        periods: list[str],
        data: dict[str, list[int]],
        show_labels: bool,
        step: int,
        target_line: int | None = None,
    ) -> None:
        fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=130)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["ax_bg"])

        x = np.arange(len(periods))
        n = len(series_names)
        markers = ["o", "s", "^", "D", "v", "P"]

        if chart_type == "grouped_bar":
            width = min(0.78 / n, 0.28)
            for idx, s in enumerate(series_names):
                offset = (idx - (n - 1) / 2) * width
                bars = ax.bar(x + offset, data[s], width=width * 0.92, label=s, color=palette[idx % len(palette)], zorder=3)
                if show_labels:
                    for b in bars:
                        h = int(b.get_height())
                        ax.text(
                            b.get_x() + b.get_width() / 2,
                            h + 2,
                            str(h),
                            ha="center",
                            va="bottom",
                            fontsize=8.5,
                            fontweight="bold",
                            color=theme["fg"],
                        )
            ax.set_xticks(x)
            ax.set_xticklabels(periods, color=theme["fg"], fontsize=10)
            ax.set_ylabel(unit, color=theme["fg"], fontsize=11, fontweight="bold")
            ax.yaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)

        elif chart_type == "horizontal_bar":
            height = min(0.78 / n, 0.28)
            for idx, s in enumerate(series_names):
                offset = (idx - (n - 1) / 2) * height
                bars = ax.barh(x + offset, data[s], height=height * 0.92, label=s, color=palette[idx % len(palette)], zorder=3)
                if show_labels:
                    for b in bars:
                        w = int(b.get_width())
                        ax.text(
                            w + 2,
                            b.get_y() + b.get_height() / 2,
                            str(w),
                            ha="left",
                            va="center",
                            fontsize=8.5,
                            fontweight="bold",
                            color=theme["fg"],
                        )
            ax.set_yticks(x)
            ax.set_yticklabels(periods, color=theme["fg"], fontsize=10)
            ax.set_xlabel(unit, color=theme["fg"], fontsize=11, fontweight="bold")
            ax.xaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)

        elif chart_type == "stacked_bar":
            bottom = np.zeros(len(periods))
            for idx, s in enumerate(series_names):
                vals = np.array(data[s])
                bars = ax.bar(x, vals, width=0.55, bottom=bottom, label=s, color=palette[idx % len(palette)], zorder=3)
                if show_labels:
                    for b_i, b in enumerate(bars):
                        ax.text(
                            b.get_x() + b.get_width() / 2,
                            bottom[b_i] + vals[b_i] / 2,
                            str(int(vals[b_i])),
                            ha="center",
                            va="center",
                            fontsize=8.5,
                            fontweight="bold",
                            color="#FFFFFF",
                        )
                bottom += vals
            ax.set_xticks(x)
            ax.set_xticklabels(periods, color=theme["fg"], fontsize=10)
            ax.set_ylabel(unit, color=theme["fg"], fontsize=11, fontweight="bold")
            ax.yaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)

        else:  # multi_line
            for idx, s in enumerate(series_names):
                ax.plot(
                    x,
                    data[s],
                    marker=markers[idx % len(markers)],
                    linewidth=2.4,
                    markersize=7,
                    label=s,
                    color=palette[idx % len(palette)],
                    zorder=4,
                )
                if show_labels:
                    for i, v in enumerate(data[s]):
                        ax.annotate(
                            str(v),
                            (x[i], v),
                            textcoords="offset points",
                            xytext=(0, 8),
                            ha="center",
                            fontsize=8.5,
                            fontweight="bold",
                            color=theme["fg"],
                        )
            ax.set_xticks(x)
            ax.set_xticklabels(periods, color=theme["fg"], fontsize=10)
            ax.set_ylabel(unit, color=theme["fg"], fontsize=11, fontweight="bold")
            ax.yaxis.grid(True, linestyle="--", alpha=0.65, color=theme["grid"], zorder=0)
            ax.xaxis.grid(True, linestyle=":", alpha=0.4, color=theme["grid"], zorder=0)

        if target_line is not None and chart_type in {"grouped_bar", "multi_line"}:
            ax.axhline(
                y=target_line,
                color="#DC2626",
                linestyle="--",
                linewidth=1.9,
                alpha=0.9,
                zorder=5,
                label=f"Target ({target_line} {unit})",
            )
            ax.text(
                len(periods) - 0.55,
                target_line + 3,
                f"Target: {target_line}",
                color="#FFFFFF",
                fontsize=8.2,
                fontweight="bold",
                ha="right",
                va="bottom",
                bbox={"boxstyle": "round,pad=0.22", "facecolor": "#DC2626", "edgecolor": "none"},
                zorder=6,
            )

        ax.set_title(title, color=theme["fg"], fontsize=14, fontweight="bold", pad=16)
        ax.tick_params(colors=theme["fg"])
        for spine in ax.spines.values():
            spine.set_color(theme["grid"])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        legend = ax.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, -0.12),
            ncol=min(len(series_names), 5),
            frameon=True,
            facecolor=theme["bg"],
            edgecolor=theme["grid"],
        )
        for text in legend.get_texts():
            text.set_color(theme["fg"])

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)
