"""Domain 2: System Architecture DAGs & Conditional Decision-Diamond Flowcharts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx

from src.domains.base import DomainGenerator, register_domain
from src.schema import Difficulty, VisualTask

FLOW_THEMES = [
    {
        "name": "order_pipeline",
        "title": "E-Commerce Order Fulfillment Pipeline",
        "unit": "ms",
        "start": "Order Intake",
        "end": "Dispatched",
        "pool": [
            "Auth Check", "Fraud Scan", "Inventory Lock", "Payment Capture",
            "Tax Calc", "Warehouse Route", "Label Print", "Carrier API",
            "Retry Queue", "Manual Audit", "Notify Queue",
        ],
    },
    {
        "name": "cicd_pipeline",
        "title": "Cloud CI/CD Deployment Workflow",
        "unit": "sec",
        "start": "Git Push",
        "end": "Prod Live",
        "pool": [
            "Lint Stage", "Unit Tests", "SAST Scan", "Build Image",
            "Sign Artifact", "Staging Deploy", "Canary Check", "Load Test",
            "Rollback Gate", "Cache Warm", "CDN Purge",
        ],
    },
    {
        "name": "loan_triage",
        "title": "Automated Credit Underwriting Flow",
        "unit": "ms",
        "start": "App Submit",
        "end": "Decision Out",
        "pool": [
            "KYC Verify", "Bureau Pull", "Income Parse", "Risk Model",
            "Policy Engine", "Limit Calc", "Compliance Log", "Secondary Check",
            "Doc OCR", "Rate Quote", "Ledger Write",
        ],
    },
]

COLOR_THEMES = [
    {"name": "blueprint_light", "bg": "#F8FAFC", "node_bg": "#FFFFFF", "border": "#2563EB", "text": "#0F172A", "edge": "#334155", "start": "#DCFCE7", "end": "#DBEAFE", "blocked": "#FEE2E2"},
    {"name": "slate_modern", "bg": "#FFFFFF", "node_bg": "#F1F5F9", "border": "#475569", "text": "#0F172A", "edge": "#1E293B", "start": "#D1FAE5", "end": "#E0E7FF", "blocked": "#FECACA"},
    {"name": "warm_ops", "bg": "#FFFBEB", "node_bg": "#FFFFFF", "border": "#D97706", "text": "#1C1917", "edge": "#44403C", "start": "#DCFCE7", "end": "#FEF3C7", "blocked": "#FEE2E2"},
]


@register_domain
class FlowchartsGenerator(DomainGenerator):
    domain_name = "flowcharts"
    display_name = "System Architecture & Flowcharts"
    description = "Weighted microservice DAGs and conditional YES/NO decision-diamond flowcharts testing arrow tracing, logic execution, and constrained pathfinding."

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

        # Keep Hard slot 0 always a dense crossing-arrow DAG; mix Decision-Diamonds on other slots
        use_decision_tree = (
            (task_index % 2 == 1)
            if difficulty == "hard"
            else ((task_index % 2 == 1) or (rng.random() < 0.45))
        )
        if use_decision_tree:
            return self._generate_decision_flowchart(rng, seed, difficulty, task_id, image_path)

        flow = rng.choice(FLOW_THEMES)
        theme = rng.choice(COLOR_THEMES)
        orientation = rng.choice(["LR", "TB"])

        if difficulty == "easy":
            layers = [1, 2, 1, 1]
        elif difficulty == "medium":
            layers = [1, 2, 2, 2, 1]
        else:
            layers = [1, 3, 3, 2, 1]

        G, pos, node_layers = self._build_dag(rng, flow, layers, orientation, difficulty)
        q_info, blocked_node = self._build_question(rng, G, flow, difficulty, node_layers)

        self._render_flowchart(
            image_path=image_path,
            G=G,
            pos=pos,
            flow=flow,
            theme=theme,
            orientation=orientation,
            blocked_node=blocked_node,
        )

        edges_serializable = [
            {"from": u, "to": v, "weight": d["weight"], "label": d.get("label", "")}
            for u, v, d in G.edges(data=True)
        ]

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"{orientation}:{q_info['q_type']}",
            reasoning_skill=q_info["skill"],
            image_path=str(image_path),
            question=q_info["question"],
            answer_type=q_info["answer_type"],
            ground_truth=str(q_info["ground_truth"]),
            answer_format_hint=q_info["format_hint"],
            numeric_tolerance=0.0,
            choices=q_info.get("choices", []),
            scene_graph={
                "archetype": "weighted_dag",
                "theme": flow["name"],
                "orientation": orientation,
                "unit": flow["unit"],
                "nodes": list(G.nodes()),
                "edges": edges_serializable,
                "blocked_node": blocked_node,
            },
            metadata={
                "n_nodes": G.number_of_nodes(),
                "n_edges": G.number_of_edges(),
                "color_theme": theme["name"],
            },
        )

    def _generate_decision_flowchart(
        self,
        rng: Any,
        seed: int,
        difficulty: Difficulty,
        task_id: str,
        image_path: Path,
    ) -> VisualTask:
        """Generate a true rotated Decision-Diamond YES/NO conditional execution flowchart."""
        theme = rng.choice(COLOR_THEMES)
        t_amt = rng.choice([300, 500, 750, 1000])
        t_risk = rng.choice([35, 50, 65])
        t_score = rng.choice([600, 680, 720])

        # Concrete input values guaranteed not to sit on exact boundary ties
        amt = rng.choice([v for v in [150, 420, 640, 880, 1250] if v != t_amt])
        risk = rng.choice([v for v in [18, 42, 58, 78] if v != t_risk])
        score = rng.choice([v for v in [540, 640, 710, 790] if v != t_score])
        vip = rng.choice(["Yes", "No"])

        # Step latencies along branches (ms)
        w_start = rng.choice([15, 20, 25, 30])
        w_d1_y, w_d1_n = rng.choice([25, 35, 45]), rng.choice([20, 30, 40])
        w_d2a_y, w_d2a_n = rng.choice([40, 55, 70]), rng.choice([30, 50, 60])
        w_d2b_y, w_d2b_n = rng.choice([20, 35, 50]), rng.choice([45, 65, 80])

        # Evaluate exact conditional decision tree
        outcomes = ["Escalate Hold", "Manual Review", "VIP Fast-Track", "Auto Approve"]
        trace_ms = w_start
        if amt > t_amt:
            trace_ms += w_d1_y
            if risk >= t_risk:
                trace_ms += w_d2a_y
                final_outcome = "Escalate Hold"
            else:
                trace_ms += w_d2a_n
                final_outcome = "Manual Review"
        else:
            trace_ms += w_d1_n
            if vip == "Yes" or (difficulty == "hard" and score >= t_score):
                trace_ms += w_d2b_y
                final_outcome = "VIP Fast-Track"
            else:
                trace_ms += w_d2b_n
                final_outcome = "Auto Approve"

        d2b_label = f"VIP == Yes\nor Score >= {t_score}?" if difficulty == "hard" else "VIP == Yes?"

        # Render crisp decision-diamond diagram
        fig, ax = plt.subplots(figsize=(11.5, 8.2), dpi=130)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["bg"])

        # Input Context Banner at top
        input_text = f"INPUT CONTEXT:   Amount = ${amt}   |   Risk = {risk}   |   VIP = {vip}"
        if difficulty == "hard":
            input_text += f"   |   Credit Score = {score}"
        ax.text(
            0.0, 4.95, input_text,
            ha="center", va="center", fontsize=10.5, fontweight="bold", color="#FFFFFF",
            bbox={"boxstyle": "round,pad=0.45", "facecolor": "#0F172A", "edgecolor": "#334155", "linewidth": 1.5},
            zorder=6,
        )

        def draw_box(x: float, y: float, text: str, fc: str, ec: str, w: float = 2.4, h: float = 0.8) -> None:
            box = mpatches.FancyBboxPatch(
                (x - w / 2, y - h / 2), w, h,
                boxstyle="round,pad=0.08,rounding_size=0.18", facecolor=fc, edgecolor=ec, linewidth=2.0, zorder=4
            )
            ax.add_patch(box)
            ax.text(x, y, text, ha="center", va="center", fontsize=9.5, fontweight="bold", color=theme["text"], zorder=6)

        def draw_diamond(x: float, y: float, text: str, rx: float = 1.55, ry: float = 0.82) -> None:
            pts = [(x, y + ry), (x + rx, y), (x, y - ry), (x - rx, y)]
            poly = mpatches.Polygon(pts, closed=True, facecolor="#FEF3C7", edgecolor="#D97706", linewidth=2.1, zorder=4)
            ax.add_patch(poly)
            ax.text(x, y, text, ha="center", va="center", fontsize=9.0, fontweight="bold", color="#78350F", zorder=6)

        def draw_edge(p1: tuple[float, float], p2: tuple[float, float], tag: str, wt: int, color: str) -> None:
            arrow = mpatches.FancyArrowPatch(
                p1, p2, arrowstyle="-|>,head_length=8,head_width=5", linewidth=2.0, color=color, zorder=2
            )
            ax.add_patch(arrow)
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            lbl = f"{tag} ({wt}ms)" if tag else f"{wt}ms"
            ax.text(
                mx, my, lbl, ha="center", va="center", fontsize=8.3, fontweight="bold",
                color="#FFFFFF" if tag else "#0F172A",
                bbox={"boxstyle": "round,pad=0.22", "facecolor": color if tag else "#FEF9C3", "edgecolor": "none"},
                zorder=5,
            )

        # Nodes
        draw_box(0.0, 3.85, "START\nRequest Triage", theme["start"], "#16A34A", w=2.4, h=0.72)
        draw_diamond(0.0, 2.25, f"Amount > ${t_amt}?")
        draw_diamond(-3.2, 0.35, f"Risk >= {t_risk}?")
        draw_diamond(3.2, 0.35, d2b_label, rx=1.7, ry=0.88)

        draw_box(-4.8, -1.75, "Escalate Hold", "#FEE2E2", "#DC2626", w=2.2, h=0.75)
        draw_box(-1.6, -1.75, "Manual Review", "#FEF3C7", "#D97706", w=2.2, h=0.75)
        draw_box(1.6, -1.75, "VIP Fast-Track", "#DBEAFE", "#2563EB", w=2.2, h=0.75)
        draw_box(4.8, -1.75, "Auto Approve", "#DCFCE7", "#16A34A", w=2.2, h=0.75)

        # Edges
        draw_edge((0.0, 3.45), (0.0, 3.10), "", w_start, "#334155")
        draw_edge((-1.3, 2.05), (-3.2, 1.22), "YES", w_d1_y, "#16A34A")
        draw_edge((1.3, 2.05), (3.2, 1.26), "NO", w_d1_n, "#DC2626")
        draw_edge((-4.0, -0.25), (-4.8, -1.32), "YES", w_d2a_y, "#16A34A")
        draw_edge((-2.4, -0.25), (-1.6, -1.32), "NO", w_d2a_n, "#DC2626")
        draw_edge((2.4, -0.28), (1.6, -1.32), "YES", w_d2b_y, "#16A34A")
        draw_edge((4.0, -0.28), (4.8, -1.32), "NO", w_d2b_n, "#DC2626")

        ax.set_xlim(-6.4, 6.4)
        ax.set_ylim(-2.5, 5.55)
        ax.axis("off")
        ax.set_title("Conditional Policy Decision Flowchart", fontsize=14, fontweight="bold", color=theme["text"], pad=8)

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)

        req_desc = f"Amount=${amt}, Risk={risk}, VIP={vip}" + (f", Score={score}" if difficulty == "hard" else "")
        if difficulty == "hard":
            question = (
                f"For the shown INPUT CONTEXT ({req_desc}), trace the YES/NO decision diamonds from START to the final outcome box. "
                "What is the TOTAL processing time (ms) along the exact executed path?"
            )
            ans_type = "integer"
            gt = str(trace_ms)
            fmt = "Respond with a single integer (no units)."
            choices: list[str] = []
            skill = "conditional_program_execution_math"
            q_type = "decision_trace_latency"
        else:
            question = (
                f"For the shown INPUT CONTEXT ({req_desc}), trace the YES/NO decision diamonds from START. "
                "Which final outcome box is reached?"
            )
            ans_type = "choice"
            gt = final_outcome
            fmt = f"Respond with the exact outcome box name only: {', '.join(outcomes)}."
            choices = outcomes
            skill = "conditional_program_execution"
            q_type = "decision_trace_outcome"

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"decision_diamond:{q_type}",
            reasoning_skill=skill,
            image_path=str(image_path),
            question=question,
            answer_type=ans_type,
            ground_truth=gt,
            answer_format_hint=fmt,
            numeric_tolerance=0.0,
            choices=choices,
            scene_graph={
                "archetype": "decision_diamond",
                "inputs": {"amount": amt, "risk": risk, "vip": vip, "score": score},
                "thresholds": {"amount": t_amt, "risk": t_risk, "score": t_score},
                "weights": {
                    "start": w_start, "d1_y": w_d1_y, "d1_n": w_d1_n,
                    "d2a_y": w_d2a_y, "d2a_n": w_d2a_n, "d2b_y": w_d2b_y, "d2b_n": w_d2b_n,
                },
                "difficulty": difficulty,
                "expected_outcome": final_outcome,
                "expected_latency_ms": trace_ms,
            },
            metadata={"color_theme": theme["name"]},
        )

    def _build_dag(
        self,
        rng: Any,
        flow: dict[str, Any],
        layers: list[int],
        orientation: str,
        difficulty: Difficulty,
    ) -> tuple[nx.DiGraph, dict[str, tuple[float, float]], list[list[str]]]:
        G = nx.DiGraph()
        middle_count = sum(layers[1:-1])
        middle_names = rng.sample(flow["pool"], middle_count)

        node_layers: list[list[str]] = [[flow["start"]]]
        idx = 0
        for count in layers[1:-1]:
            node_layers.append(middle_names[idx : idx + count])
            idx += count
        node_layers.append([flow["end"]])

        pos: dict[str, tuple[float, float]] = {}
        for l_idx, layer_nodes in enumerate(node_layers):
            n = len(layer_nodes)
            for k, name in enumerate(layer_nodes):
                G.add_node(name, layer=l_idx)
                spread = (k - (n - 1) / 2) * 2.4
                if orientation == "LR":
                    pos[name] = (l_idx * 3.2, -spread)
                else:
                    pos[name] = (spread * 1.4, -l_idx * 2.3)

        for l_idx in range(len(node_layers) - 1):
            curr_layer = node_layers[l_idx]
            next_layer = node_layers[l_idx + 1]
            for u in curr_layer:
                v = rng.choice(next_layer)
                G.add_edge(u, v, weight=rng.randint(2, 18) * 5)
            for v in next_layer:
                if G.in_degree(v) == 0:
                    u = rng.choice(curr_layer)
                    G.add_edge(u, v, weight=rng.randint(2, 18) * 5)

            extra_prob = 0.25 if difficulty == "easy" else (0.55 if difficulty == "medium" else 0.72)
            for u in curr_layer:
                for v in next_layer:
                    if not G.has_edge(u, v) and rng.random() < extra_prob:
                        G.add_edge(u, v, weight=rng.randint(2, 18) * 5)

        if difficulty == "hard" and len(node_layers) >= 4:
            u = rng.choice(node_layers[1])
            v = rng.choice(node_layers[3])
            if not G.has_edge(u, v):
                G.add_edge(u, v, weight=rng.randint(8, 24) * 5)

        return G, pos, node_layers

    def _build_question(
        self,
        rng: Any,
        G: nx.DiGraph,
        flow: dict[str, Any],
        difficulty: Difficulty,
        node_layers: list[list[str]],
    ) -> tuple[dict[str, Any], str | None]:
        start = flow["start"]
        end = flow["end"]
        unit = flow["unit"]

        if difficulty == "easy":
            q_type = rng.choice(["out_degree_count", "direct_edge_weight", "min_hops"])
            if q_type == "out_degree_count":
                candidates = [n for n in G.nodes() if n != end]
                target = rng.choice(candidates)
                return (
                    {
                        "q_type": q_type,
                        "skill": "graph_arrow_counting",
                        "question": f"How many outgoing arrows leave the '{target}' box?",
                        "answer_type": "integer",
                        "ground_truth": G.out_degree(target),
                        "format_hint": "Respond with a single integer.",
                    },
                    None,
                )
            if q_type == "direct_edge_weight":
                u, v = rng.choice(list(G.edges()))
                return (
                    {
                        "q_type": q_type,
                        "skill": "edge_label_extraction",
                        "question": f"What is the latency ({unit}) shown on the direct arrow from '{u}' to '{v}'?",
                        "answer_type": "integer",
                        "ground_truth": G[u][v]["weight"],
                        "format_hint": "Respond with a single integer (no units).",
                    },
                    None,
                )
            return (
                {
                    "q_type": "min_hops",
                    "skill": "path_tracing",
                    "question": f"What is the minimum number of arrows (hops) needed to travel from '{start}' to '{end}'?",
                    "answer_type": "integer",
                    "ground_truth": nx.shortest_path_length(G, source=start, target=end),
                    "format_hint": "Respond with a single integer.",
                },
                None,
            )

        if difficulty == "medium":
            q_type = rng.choice(["shortest_latency", "specific_path_sum"])
            if q_type == "specific_path_sum":
                all_paths = list(nx.all_simple_paths(G, source=start, target=end))
                chosen_path = rng.choice(all_paths)
                total = sum(G[chosen_path[i]][chosen_path[i + 1]]["weight"] for i in range(len(chosen_path) - 1))
                route_str = " -> ".join(chosen_path)
                return (
                    {
                        "q_type": q_type,
                        "skill": "multi_step_path_math",
                        "question": f"Following the exact path {route_str}, what is the total latency ({unit})?",
                        "answer_type": "integer",
                        "ground_truth": total,
                        "format_hint": "Respond with a single integer (no units).",
                    },
                    None,
                )
            return (
                {
                    "q_type": "shortest_latency",
                    "skill": "weighted_path_optimization",
                    "question": f"What is the minimum total latency ({unit}) along any valid directed path from '{start}' to '{end}'?",
                    "answer_type": "integer",
                    "ground_truth": nx.shortest_path_length(G, source=start, target=end, weight="weight"),
                    "format_hint": "Respond with a single integer (no units).",
                },
                None,
            )

        middle_nodes = [n for layer in node_layers[1:-1] for n in layer]
        rng.shuffle(middle_nodes)
        blocked_node = None
        for cand in middle_nodes:
            H = G.copy()
            H.remove_node(cand)
            if nx.has_path(H, start, end):
                orig_path = nx.shortest_path(G, start, end, weight="weight")
                if cand in orig_path:
                    blocked_node = cand
                    break
                if blocked_node is None:
                    blocked_node = cand

        H = G.copy()
        if blocked_node:
            H.remove_node(blocked_node)
        min_cost = nx.shortest_path_length(H, source=start, target=end, weight="weight")
        return (
            {
                "q_type": "constrained_shortest_latency",
                "skill": "constrained_graph_pathfinding",
                "question": (
                    f"The red OFFLINE node '{blocked_node}' cannot be used. "
                    f"What is the minimum total latency ({unit}) along a valid directed path from '{start}' to '{end}' avoiding '{blocked_node}'?"
                ),
                "answer_type": "integer",
                "ground_truth": min_cost,
                "format_hint": "Respond with a single integer (no units).",
            },
            blocked_node,
        )

    def _render_flowchart(
        self,
        image_path: Path,
        G: nx.DiGraph,
        pos: dict[str, tuple[float, float]],
        flow: dict[str, Any],
        theme: dict[str, str],
        orientation: str,
        blocked_node: str | None,
    ) -> None:
        figsize = (12.4, 7.0) if orientation == "LR" else (9.8, 10.8)
        fig, ax = plt.subplots(figsize=figsize, dpi=160)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["bg"])

        # Cloud Architecture Swimlane zones behind nodes
        xs_all = [p[0] for p in pos.values()]
        ys_all = [p[1] for p in pos.values()]
        min_x, max_x = min(xs_all) - 1.7, max(xs_all) + 1.7
        min_y, max_y = min(ys_all) - 1.25, max(ys_all) + 1.35
        swim_colors = ["#EFF6FF", "#F0FDF4", "#FEFCE8"]
        swim_names = ["INGRESS / EDGE", "CORE COMPUTE", "SETTLEMENT / OUTPUT"]
        if orientation == "LR":
            span = (max_x - min_x) / 3.0
            for i in range(3):
                sx0 = min_x + i * span
                band = mpatches.Rectangle((sx0, min_y), span, max_y - min_y, facecolor=swim_colors[i], edgecolor="#CBD5E1", linewidth=0.8, linestyle="--", alpha=0.55, zorder=0)
                ax.add_patch(band)
                ax.text(sx0 + span / 2, max_y - 0.18, swim_names[i], ha="center", va="top", fontsize=7.8, fontweight="bold", color="#64748B", zorder=1)
        else:
            span = (max_y - min_y) / 3.0
            for i in range(3):
                sy0 = max_y - (i + 1) * span
                band = mpatches.Rectangle((min_x, sy0), max_x - min_x, span, facecolor=swim_colors[i], edgecolor="#CBD5E1", linewidth=0.8, linestyle="--", alpha=0.55, zorder=0)
                ax.add_patch(band)
                ax.text(min_x + 0.18, sy0 + span - 0.16, swim_names[i], ha="left", va="top", fontsize=7.8, fontweight="bold", color="#64748B", zorder=1)

        box_w = 2.05
        box_h = 0.85

        placed_labels: list[tuple[float, float]] = []
        for idx_e, (u, v, d) in enumerate(G.edges(data=True)):
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            dx, dy = x2 - x1, y2 - y1
            dist = max((dx * dx + dy * dy) ** 0.5, 1e-6)
            sx = x1 + (dx / dist) * (box_w * 0.52 if abs(dx) > abs(dy) else box_h * 0.52)
            sy = y1 + (dy / dist) * (box_h * 0.56 if abs(dy) >= abs(dx) else box_h * 0.35)
            ex = x2 - (dx / dist) * (box_w * 0.55 if abs(dx) > abs(dy) else box_h * 0.55)
            ey = y2 - (dy / dist) * (box_h * 0.58 if abs(dy) >= abs(dx) else box_h * 0.35)

            layer_gap = abs(G.nodes[v]["layer"] - G.nodes[u]["layer"])
            if layer_gap > 1:
                rad = 0.32 if (x1 <= 0 if orientation == "TB" else y1 >= 0) else -0.32
            else:
                rad = 0.06 if (idx_e % 2 == 0) else -0.06

            arrow = mpatches.FancyArrowPatch(
                (sx, sy),
                (ex, ey),
                connectionstyle=f"arc3,rad={rad}",
                arrowstyle="-|>,head_length=8,head_width=5",
                linewidth=1.8,
                color=theme["edge"],
                zorder=2,
            )
            ax.add_patch(arrow)

            best_pos = (sx * 0.52 + ex * 0.48, sy * 0.52 + ey * 0.48)
            for frac in (0.50, 0.38, 0.62, 0.30, 0.70):
                cx = sx * (1 - frac) + ex * frac + (-dy / dist) * rad * 1.4
                cy = sy * (1 - frac) + ey * frac + (dx / dist) * rad * 1.4
                if all(((cx - px) ** 2 + (cy - py) ** 2) ** 0.5 > 0.75 for px, py in placed_labels):
                    best_pos = (cx, cy)
                    break
            placed_labels.append(best_pos)

            ax.text(
                best_pos[0],
                best_pos[1],
                f"{d['weight']}{flow['unit']}",
                ha="center",
                va="center",
                fontsize=8.2,
                fontweight="bold",
                color="#0F172A",
                bbox={"boxstyle": "round,pad=0.22", "facecolor": "#FEF9C3", "edgecolor": "#CA8A04", "linewidth": 0.9},
                zorder=5,
            )

        for node in G.nodes():
            x, y = pos[node]
            is_branch = G.out_degree(node) >= 2 and node not in {flow["start"], flow["end"], blocked_node}
            if node == flow["start"]:
                fc, ec, label = theme["start"], "#16A34A", f"START\n{node}"
            elif node == flow["end"]:
                fc, ec, label = theme["end"], "#2563EB", f"END\n{node}"
            elif node == blocked_node:
                fc, ec, label = theme["blocked"], "#DC2626", f"{node}\n[OFFLINE]"
            elif is_branch:
                fc, ec, label = "#EEF2FF", "#4F46E5", f"◇ {node}"
            else:
                fc, ec, label = theme["node_bg"], theme["border"], node

            box = mpatches.FancyBboxPatch(
                (x - box_w / 2, y - box_h / 2),
                box_w,
                box_h,
                boxstyle="round,pad=0.08,rounding_size=0.16",
                facecolor=fc,
                edgecolor=ec,
                linewidth=2.2 if node == blocked_node else 1.8,
                zorder=4,
            )
            ax.add_patch(box)
            ax.text(
                x, y, label, ha="center", va="center", fontsize=9.2, fontweight="bold",
                color="#991B1B" if node == blocked_node else theme["text"], zorder=6,
            )

        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        ax.set_xlim(min(xs) - 1.8, max(xs) + 1.8)
        ax.set_ylim(min(ys) - 1.3, max(ys) + 1.4)
        ax.set_title(
            f"{flow['title']}  (Edge weights in {flow['unit']})",
            fontsize=14, fontweight="bold", color=theme["text"], pad=14,
        )
        ax.axis("off")

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)
