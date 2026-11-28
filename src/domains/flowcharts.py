"""Domain 2: System Architecture & Process Flowcharts generator."""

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
            "Auth Check",
            "Fraud Scan",
            "Inventory Lock",
            "Payment Capture",
            "Tax Calc",
            "Warehouse Route",
            "Label Print",
            "Carrier API",
            "Retry Queue",
            "Manual Audit",
            "Notify Queue",
        ],
    },
    {
        "name": "cicd_pipeline",
        "title": "Cloud CI/CD Deployment Workflow",
        "unit": "sec",
        "start": "Git Push",
        "end": "Prod Live",
        "pool": [
            "Lint Stage",
            "Unit Tests",
            "SAST Scan",
            "Build Image",
            "Sign Artifact",
            "Staging Deploy",
            "Canary Check",
            "Load Test",
            "Rollback Gate",
            "Cache Warm",
            "CDN Purge",
        ],
    },
    {
        "name": "loan_triage",
        "title": "Automated Credit Underwriting Flow",
        "unit": "ms",
        "start": "App Submit",
        "end": "Decision Out",
        "pool": [
            "KYC Verify",
            "Bureau Pull",
            "Income Parse",
            "Risk Model",
            "Policy Engine",
            "Limit Calc",
            "Compliance Log",
            "Secondary Check",
            "Doc OCR",
            "Rate Quote",
            "Ledger Write",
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
    description = "Directed DAG process and microservice flowcharts testing arrow tracing, conditional branches, and shortest-path latency."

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

        flow = rng.choice(FLOW_THEMES)
        theme = rng.choice(COLOR_THEMES)
        orientation = rng.choice(["LR", "TB"])

        if difficulty == "easy":
            layers = [1, 2, 1, 1]  # 5 nodes
        elif difficulty == "medium":
            layers = [1, 2, 2, 2, 1]  # 8 nodes
        else:
            layers = [1, 3, 3, 2, 1]  # 10 nodes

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

        # Connect consecutive layers ensuring every node has >=1 in-edge (except start) and >=1 out-edge (except end)
        for l_idx in range(len(node_layers) - 1):
            curr_layer = node_layers[l_idx]
            next_layer = node_layers[l_idx + 1]

            # Ensure every curr connects to at least one next
            for u in curr_layer:
                v = rng.choice(next_layer)
                G.add_edge(u, v, weight=rng.randint(2, 18) * 5)

            # Ensure every next has at least one incoming edge
            for v in next_layer:
                if G.in_degree(v) == 0:
                    u = rng.choice(curr_layer)
                    G.add_edge(u, v, weight=rng.randint(2, 18) * 5)

            # Add extra cross-links on medium/hard for branching & crossing arrows
            extra_prob = 0.25 if difficulty == "easy" else (0.55 if difficulty == "medium" else 0.72)
            for u in curr_layer:
                for v in next_layer:
                    if not G.has_edge(u, v) and rng.random() < extra_prob:
                        G.add_edge(u, v, weight=rng.randint(2, 18) * 5)

        # Add 1-2 skip-layer edges on Hard to create realistic bypasses & crossings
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
                deg = G.out_degree(target)
                return (
                    {
                        "q_type": q_type,
                        "skill": "graph_arrow_counting",
                        "question": f"How many outgoing arrows leave the '{target}' box?",
                        "answer_type": "integer",
                        "ground_truth": deg,
                        "format_hint": "Respond with a single integer.",
                    },
                    None,
                )
            if q_type == "direct_edge_weight":
                u, v = rng.choice(list(G.edges()))
                w = G[u][v]["weight"]
                return (
                    {
                        "q_type": q_type,
                        "skill": "edge_label_extraction",
                        "question": f"What is the latency ({unit}) shown on the direct arrow from '{u}' to '{v}'?",
                        "answer_type": "integer",
                        "ground_truth": w,
                        "format_hint": "Respond with a single integer (no units).",
                    },
                    None,
                )
            hops = nx.shortest_path_length(G, source=start, target=end)
            return (
                {
                    "q_type": "min_hops",
                    "skill": "path_tracing",
                    "question": f"What is the minimum number of arrows (hops) needed to travel from '{start}' to '{end}'?",
                    "answer_type": "integer",
                    "ground_truth": hops,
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
            min_cost = nx.shortest_path_length(G, source=start, target=end, weight="weight")
            return (
                {
                    "q_type": "shortest_latency",
                    "skill": "weighted_path_optimization",
                    "question": f"What is the minimum total latency ({unit}) along any valid directed path from '{start}' to '{end}'?",
                    "answer_type": "integer",
                    "ground_truth": min_cost,
                    "format_hint": "Respond with a single integer (no units).",
                },
                None,
            )

        # Hard: shortest path avoiding a blocked/offline node (marked red in diagram)
        middle_nodes = [n for layer in node_layers[1:-1] for n in layer]
        rng.shuffle(middle_nodes)
        blocked_node = None
        for cand in middle_nodes:
            H = G.copy()
            H.remove_node(cand)
            if nx.has_path(H, start, end):
                # Prefer blocking a node on the original shortest path so the constraint truly matters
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
        figsize = (12.0, 6.8) if orientation == "LR" else (9.5, 10.5)
        fig, ax = plt.subplots(figsize=figsize, dpi=130)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["bg"])

        box_w = 2.05
        box_h = 0.85

        # Draw directed edges first with crisp arrows & collision-avoidant weight badges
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

            # Pick a label position along the edge that avoids colliding with previously placed badges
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

        # Draw nodes (branching decision nodes get subtle amber/indigo diamond indicator)
        for node in G.nodes():
            x, y = pos[node]
            is_branch = G.out_degree(node) >= 2 and node not in {flow["start"], flow["end"], blocked_node}
            if node == flow["start"]:
                fc = theme["start"]
                ec = "#16A34A"
                label = f"START\n{node}"
            elif node == flow["end"]:
                fc = theme["end"]
                ec = "#2563EB"
                label = f"END\n{node}"
            elif node == blocked_node:
                fc = theme["blocked"]
                ec = "#DC2626"
                label = f"{node}\n[OFFLINE]"
            elif is_branch:
                fc = "#EEF2FF"
                ec = "#4F46E5"
                label = f"◇ {node}"
            else:
                fc = theme["node_bg"]
                ec = theme["border"]
                label = node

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
                x,
                y,
                label,
                ha="center",
                va="center",
                fontsize=9.2,
                fontweight="bold",
                color="#991B1B" if node == blocked_node else theme["text"],
                zorder=6,
            )

        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        ax.set_xlim(min(xs) - 1.8, max(xs) + 1.8)
        ax.set_ylim(min(ys) - 1.3, max(ys) + 1.4)
        ax.set_title(
            f"{flow['title']}  (Edge weights in {flow['unit']})",
            fontsize=14,
            fontweight="bold",
            color=theme["text"],
            pad=14,
        )
        ax.axis("off")

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)
