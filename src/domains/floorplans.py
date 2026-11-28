"""Domain 3: 2D Architectural & Warehouse Floor Plans generator."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt

from src.domains.base import DomainGenerator, register_domain
from src.schema import Difficulty, VisualTask

FACILITIES = [
    {
        "name": "office",
        "title": "Corporate Office Floor Plan",
        "rooms": [
            "Lobby", "Conf A", "Conf B", "Open Desk", "Server Rm", "Kitchen",
            "HR Suite", "Finance", "Exec Rm", "Storage", "Print Hub", "Exit Hall",
        ],
    },
    {
        "name": "warehouse",
        "title": "Logistics Warehouse Layout",
        "rooms": [
            "Dock A", "Dock B", "Receiving", "Cold Zone", "Packing", "QC Lab",
            "Pallet Bay", "Hazmat", "Dispatch", "Office", "Tool Crib", "Exit Gate",
        ],
    },
    {
        "name": "clinic",
        "title": "Medical Research Wing Floor Plan",
        "rooms": [
            "Reception", "Triage", "Lab 1", "Lab 2", "Imaging", "Pharmacy",
            "Sterile", "Records", "Nurse Stn", "Lounge", "Supply", "Exit",
        ],
    },
]

PLAN_THEMES = [
    {"name": "architect_light", "bg": "#FFFFFF", "room": "#F8FAFC", "wall": "#0F172A", "door": "#16A34A", "text": "#0F172A", "red": "#FEE2E2", "red_edge": "#DC2626"},
    {"name": "cad_blueprint", "bg": "#EFF6FF", "room": "#DBEAFE", "wall": "#1E3A8A", "door": "#059669", "text": "#1E3A8A", "red": "#FECACA", "red_edge": "#B91C1C"},
    {"name": "studio_warm", "bg": "#FEFCE8", "room": "#FFFFFF", "wall": "#292524", "door": "#0D9488", "text": "#1C1917", "red": "#FEE2E2", "red_edge": "#DC2626"},
]


@register_domain
class FloorPlansGenerator(DomainGenerator):
    domain_name = "floorplans"
    display_name = "2D Architectural Floor Plans"
    description = "2D room blueprints with solid walls, explicit doorways, room dimensions, and restricted Red Zones testing spatial adjacency and pathfinding."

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

        facility = rng.choice(FACILITIES)
        theme = rng.choice(PLAN_THEMES)

        if difficulty == "easy":
            rows, cols = 2, 3  # 6 rooms
            extra_door_prob = 0.25
        elif difficulty == "medium":
            rows, cols = 3, 3  # 9 rooms
            extra_door_prob = 0.30
        else:
            rows, cols = 3, 4  # 12 rooms
            extra_door_prob = 0.35

        room_names = rng.sample(facility["rooms"], rows * cols)
        grid: dict[tuple[int, int], str] = {}
        coords: dict[str, tuple[int, int]] = {}
        dims: dict[str, tuple[int, int]] = {}
        idx = 0
        for r in range(rows):
            for c in range(cols):
                name = room_names[idx]
                grid[(r, c)] = name
                coords[name] = (r, c)
                dims[name] = (rng.randint(3, 9), rng.randint(3, 8))
                idx += 1

        # Build connected doorway graph via randomized spanning tree + extra doors
        doors = self._build_doors(rng, rows, cols, grid, extra_door_prob)
        adj: dict[str, set[str]] = {n: set() for n in room_names}
        for a, b in doors:
            adj[a].add(b)
            adj[b].add(a)

        q_info, red_zones, highlight_pair = self._build_question(
            rng=rng,
            difficulty=difficulty,
            room_names=room_names,
            dims=dims,
            adj=adj,
        )

        self._render_floorplan(
            image_path=image_path,
            rows=rows,
            cols=cols,
            grid=grid,
            dims=dims,
            doors=doors,
            red_zones=red_zones,
            highlight_pair=highlight_pair,
            facility=facility,
            theme=theme,
        )

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"{rows}x{cols}:{q_info['q_type']}",
            reasoning_skill=q_info["skill"],
            image_path=str(image_path),
            question=q_info["question"],
            answer_type=q_info["answer_type"],
            ground_truth=str(q_info["ground_truth"]),
            answer_format_hint=q_info["format_hint"],
            numeric_tolerance=0.0,
            choices=q_info.get("choices", []),
            scene_graph={
                "facility": facility["name"],
                "grid_shape": [rows, cols],
                "rooms": {
                    name: {
                        "row": coords[name][0],
                        "col": coords[name][1],
                        "width_m": dims[name][0],
                        "height_m": dims[name][1],
                        "area_sqm": dims[name][0] * dims[name][1],
                    }
                    for name in room_names
                },
                "doors": [list(pair) for pair in sorted(doors)],
                "red_zones": sorted(red_zones),
            },
            metadata={"theme": theme["name"], "n_rooms": len(room_names), "n_doors": len(doors)},
        )

    @staticmethod
    def _build_doors(
        rng: Any,
        rows: int,
        cols: int,
        grid: dict[tuple[int, int], str],
        extra_prob: float,
    ) -> set[tuple[str, str]]:
        # Randomized DFS spanning tree ensures full connectivity
        visited = {(0, 0)}
        stack = [(0, 0)]
        doors: set[tuple[str, str]] = set()
        while stack:
            r, c = stack[-1]
            neighbors = [
                (nr, nc)
                for nr, nc in [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
                if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in visited
            ]
            if neighbors:
                nr, nc = rng.choice(neighbors)
                visited.add((nr, nc))
                a, b = sorted([grid[(r, c)], grid[(nr, nc)]])
                doors.add((a, b))
                stack.append((nr, nc))
            else:
                stack.pop()

        # Add extra doors for alternative routes
        for r in range(rows):
            for c in range(cols):
                for nr, nc in [(r + 1, c), (r, c + 1)]:
                    if nr < rows and nc < cols:
                        a, b = sorted([grid[(r, c)], grid[(nr, nc)]])
                        if (a, b) not in doors and rng.random() < extra_prob:
                            doors.add((a, b))
        return doors

    @staticmethod
    def _bfs_distance(adj: dict[str, set[str]], start: str, goal: str, blocked: set[str]) -> int | None:
        if start in blocked or goal in blocked:
            return None
        q: deque[tuple[str, int]] = deque([(start, 0)])
        seen = {start}
        while q:
            curr, dist = q.popleft()
            if curr == goal:
                return dist
            for nxt in adj[curr]:
                if nxt not in seen and nxt not in blocked:
                    seen.add(nxt)
                    q.append((nxt, dist + 1))
        return None

    def _build_question(
        self,
        rng: Any,
        difficulty: Difficulty,
        room_names: list[str],
        dims: dict[str, tuple[int, int]],
        adj: dict[str, set[str]],
    ) -> tuple[dict[str, Any], set[str], tuple[str, str] | None]:
        if difficulty == "easy":
            q_type = rng.choice(["door_count", "largest_area"])
            if q_type == "door_count":
                target = rng.choice(room_names)
                return (
                    {
                        "q_type": q_type,
                        "skill": "spatial_door_counting",
                        "question": f"How many green doorways connect directly to '{target}'?",
                        "answer_type": "integer",
                        "ground_truth": len(adj[target]),
                        "format_hint": "Respond with a single integer.",
                    },
                    set(),
                    None,
                )
            # Ensure unique largest area
            areas = {n: dims[n][0] * dims[n][1] for n in room_names}
            best = max(room_names, key=lambda n: areas[n])
            max_other = max(areas[n] for n in room_names if n != best)
            if areas[best] <= max_other:
                dims[best] = (9, 9)
            return (
                {
                    "q_type": "largest_area",
                    "skill": "spatial_area_comparison",
                    "question": "Which room has the largest floor area (width x height in m²)?",
                    "answer_type": "choice",
                    "ground_truth": best,
                    "choices": list(room_names),
                    "format_hint": f"Respond with the exact room name only: {', '.join(room_names)}.",
                },
                set(),
                None,
            )

        if difficulty == "medium":
            q_type = rng.choice(["shortest_door_path", "adjacent_area_sum"])
            if q_type == "adjacent_area_sum":
                candidates = [n for n in room_names if len(adj[n]) >= 2]
                target = rng.choice(candidates)
                total_area = sum(dims[nb][0] * dims[nb][1] for nb in adj[target])
                return (
                    {
                        "q_type": q_type,
                        "skill": "spatial_adjacency_math",
                        "question": f"What is the combined floor area (m²) of all rooms directly connected by a doorway to '{target}' (excluding '{target}' itself)?",
                        "answer_type": "integer",
                        "ground_truth": total_area,
                        "format_hint": "Respond with a single integer (no units).",
                    },
                    set(),
                    None,
                )
            # Pick a pair with distance >= 2
            pairs = []
            for a in room_names:
                for b in room_names:
                    if a < b:
                        d = self._bfs_distance(adj, a, b, set())
                        if d is not None and d >= 2:
                            pairs.append((a, b, d))
            a, b, dist = rng.choice(pairs)
            return (
                {
                    "q_type": "shortest_door_path",
                    "skill": "spatial_pathfinding",
                    "question": f"What is the minimum number of green doorways you must pass through to walk from '{a}' to '{b}' (you cannot walk through solid walls)?",
                    "answer_type": "integer",
                    "ground_truth": dist,
                    "format_hint": "Respond with a single integer.",
                },
                set(),
                (a, b),
            )

        # Hard: shortest path avoiding 1-2 Red Zones (restricted rooms)
        best_setup = None
        candidates = [(a, b) for a in room_names for b in room_names if a < b]
        rng.shuffle(candidates)
        for a, b in candidates[:40]:
            unrestricted = self._bfs_distance(adj, a, b, set())
            if unrestricted is None or unrestricted < 2:
                continue
            others = [n for n in room_names if n not in {a, b}]
            rng.shuffle(others)
            for rz in others:
                d_with_rz = self._bfs_distance(adj, a, b, {rz})
                if d_with_rz is not None and d_with_rz > unrestricted:
                    # Try adding a second red zone if path remains valid
                    red_set = {rz}
                    for rz2 in others:
                        if rz2 != rz:
                            d2 = self._bfs_distance(adj, a, b, red_set | {rz2})
                            if d2 is not None and d2 >= d_with_rz:
                                red_set.add(rz2)
                                d_with_rz = d2
                                break
                    best_setup = (a, b, red_set, d_with_rz)
                    break
            if best_setup:
                break

        if best_setup is None:
            # Fallback: pick any valid pair + 1 non-blocking red zone
            a, b = room_names[0], room_names[-1]
            others = [n for n in room_names if n not in {a, b}]
            red_set = set()
            for rz in others:
                if self._bfs_distance(adj, a, b, {rz}) is not None:
                    red_set = {rz}
                    break
            dist = self._bfs_distance(adj, a, b, red_set) or 1
            best_setup = (a, b, red_set, dist)

        a, b, red_zones, dist = best_setup
        return (
            {
                "q_type": "red_zone_pathfinding",
                "skill": "constrained_spatial_pathfinding",
                "question": (
                    f"You must walk from '{a}' to '{b}' using only green doorways, and you CANNOT enter any red RESTRICTED rooms. "
                    f"What is the minimum number of doorways required?"
                ),
                "answer_type": "integer",
                "ground_truth": dist,
                "format_hint": "Respond with a single integer.",
            },
            red_zones,
            (a, b),
        )

    def _render_floorplan(
        self,
        image_path: Path,
        rows: int,
        cols: int,
        grid: dict[tuple[int, int], str],
        dims: dict[str, tuple[int, int]],
        doors: set[tuple[str, str]],
        red_zones: set[str],
        highlight_pair: tuple[str, str] | None,
        facility: dict[str, Any],
        theme: dict[str, str],
    ) -> None:
        cell_w, cell_h = 3.0, 2.2
        fig, ax = plt.subplots(figsize=(cols * 2.8 + 1.4, rows * 2.3 + 1.5), dpi=130)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["bg"])

        # Draw rooms
        for (r, c), name in grid.items():
            x = c * cell_w
            y = (rows - 1 - r) * cell_h
            is_red = name in red_zones
            is_endpoint = highlight_pair is not None and name in highlight_pair

            fc = theme["red"] if is_red else ("#FEF9C3" if is_endpoint else theme["room"])
            rect = mpatches.Rectangle(
                (x, y),
                cell_w,
                cell_h,
                facecolor=fc,
                edgecolor=theme["wall"],
                linewidth=4.0,
                hatch="///" if is_red else None,
                zorder=2,
            )
            ax.add_patch(rect)

            w_m, h_m = dims[name]
            sub = "RESTRICTED" if is_red else f"{w_m}m × {h_m}m"
            pill_bg = {"boxstyle": "round,pad=0.22", "facecolor": "#FFFFFF", "edgecolor": theme["red_edge"], "alpha": 0.92} if is_red else None
            ax.text(
                x + cell_w / 2,
                y + cell_h * 0.58,
                name,
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color=theme["red_edge"] if is_red else theme["text"],
                bbox=pill_bg,
                zorder=6,
            )
            ax.text(
                x + cell_w / 2,
                y + cell_h * 0.28,
                sub,
                ha="center",
                va="center",
                fontsize=8.8,
                fontweight="bold" if is_red else "normal",
                color=theme["red_edge"] if is_red else "#475569",
                bbox={"boxstyle": "round,pad=0.16", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9} if is_red else None,
                zorder=6,
            )

        # Draw crisp green doorway openings + architectural quarter-circle door-swing arcs
        for r in range(rows):
            for c in range(cols):
                name_a = grid[(r, c)]
                x = c * cell_w
                y = (rows - 1 - r) * cell_h
                if c + 1 < cols:
                    name_b = grid[(r, c + 1)]
                    if tuple(sorted([name_a, name_b])) in doors:
                        wx = x + cell_w
                        cy = y + cell_h / 2
                        ax.plot([wx, wx], [cy - 0.36, cy + 0.36], color=theme["bg"], linewidth=7.5, zorder=3)
                        ax.plot([wx, wx], [cy - 0.36, cy + 0.36], color=theme["door"], linewidth=4.0, zorder=4)
                        arc = mpatches.Arc((wx, cy - 0.36), 0.72, 0.72, angle=0, theta1=0, theta2=90, color=theme["door"], linewidth=1.2, linestyle="--", zorder=4)
                        ax.add_patch(arc)
                        ax.scatter([wx], [cy], color=theme["door"], s=34, zorder=5)
                if r + 1 < rows:
                    name_b = grid[(r + 1, c)]
                    if tuple(sorted([name_a, name_b])) in doors:
                        cx = x + cell_w / 2
                        wy = y
                        ax.plot([cx - 0.42, cx + 0.42], [wy, wy], color=theme["bg"], linewidth=7.5, zorder=3)
                        ax.plot([cx - 0.42, cx + 0.42], [wy, wy], color=theme["door"], linewidth=4.0, zorder=4)
                        arc = mpatches.Arc((cx - 0.42, wy), 0.84, 0.84, angle=0, theta1=0, theta2=90, color=theme["door"], linewidth=1.2, linestyle="--", zorder=4)
                        ax.add_patch(arc)
                        ax.scatter([cx], [wy], color=theme["door"], s=34, zorder=5)

        # Architectural North compass & scale bar in upper margin
        top_y = rows * cell_h + 0.25
        ax.annotate(
            "N",
            xy=(cols * cell_w - 0.25, top_y + 0.28),
            xytext=(cols * cell_w - 0.25, top_y - 0.12),
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color=theme["text"],
            arrowprops={"arrowstyle": "-|>", "color": theme["text"], "lw": 1.6},
            zorder=6,
        )
        ax.plot([0.1, 1.3], [top_y, top_y], color=theme["text"], linewidth=2.2, zorder=6)
        ax.text(0.7, top_y + 0.14, "Scale: 5m", ha="center", va="bottom", fontsize=8.5, color=theme["text"], fontweight="bold")

        ax.set_xlim(-0.4, cols * cell_w + 0.4)
        ax.set_ylim(-0.6, rows * cell_h + 0.72)
        ax.set_aspect("equal")
        ax.axis("off")

        legend_items = [
            mpatches.Patch(facecolor=theme["wall"], label="Solid Wall"),
            mpatches.Patch(facecolor=theme["door"], label="Open Doorway"),
        ]
        if red_zones:
            legend_items.append(mpatches.Patch(facecolor=theme["red"], edgecolor=theme["red_edge"], hatch="///", label="Restricted Red Zone"))
        ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.06), ncol=len(legend_items), frameon=True)
        ax.set_title(facility["title"], fontsize=14, fontweight="bold", color=theme["text"], pad=12)

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)
