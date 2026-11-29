"""Domain 3: Irregular 2D Architectural & Warehouse Floor Plans (BSP Space Partitioning)."""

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
        "title": "Corporate Office Architectural Blueprint",
        "rooms": [
            "Lobby", "Conf A", "Conf B", "Open Desk", "Server Rm", "Kitchen",
            "HR Suite", "Finance", "Exec Rm", "Storage", "Print Hub", "Exit Hall",
        ],
    },
    {
        "name": "warehouse",
        "title": "Logistics Warehouse Floor Plan",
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


def _bsp_partition(rng: Any, total_w: int, total_h: int, target_rooms: int) -> list[tuple[int, int, int, int]]:
    """Generate realistic irregular architectural rooms via integer Binary Space Partitioning."""
    rects: list[tuple[int, int, int, int]] = [(0, 0, total_w, total_h)]
    min_side = 3

    for _ in range(target_rooms * 4):
        if len(rects) >= target_rooms:
            break
        splittable = [
            i for i, (_, _, w, h) in enumerate(rects)
            if w >= 2 * min_side or h >= 2 * min_side
        ]
        if not splittable:
            break
        # Prefer splitting larger rooms so proportions stay realistic
        splittable.sort(key=lambda i: rects[i][2] * rects[i][3], reverse=True)
        pick_pool = splittable[: max(1, min(3, len(splittable)))]
        idx = rng.choice(pick_pool)
        x, y, w, h = rects.pop(idx)

        can_v = w >= 2 * min_side
        can_h = h >= 2 * min_side
        if can_v and can_h:
            split_vertical = (w > h * 1.15) or (not (h > w * 1.15) and rng.random() < 0.5)
        else:
            split_vertical = can_v

        if split_vertical:
            cut = rng.randint(min_side, w - min_side)
            rects.append((x, y, cut, h))
            rects.append((x + cut, y, w - cut, h))
        else:
            cut = rng.randint(min_side, h - min_side)
            rects.append((x, y, w, cut))
            rects.append((x, y + cut, w, h - cut))

    return rects


def _shared_wall(
    r1: tuple[int, int, int, int], r2: tuple[int, int, int, int]
) -> tuple[str, float, float, float] | None:
    """Return shared wall segment ('V'|'H', coord, start, end) if overlap >= 2m."""
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    # Vertical shared wall
    if x1 + w1 == x2 or x2 + w2 == x1:
        wx = float(x1 + w1 if x1 + w1 == x2 else x1)
        lo = max(y1, y2)
        hi = min(y1 + h1, y2 + h2)
        if hi - lo >= 2:
            return ("V", wx, float(lo), float(hi))
    # Horizontal shared wall
    if y1 + h1 == y2 or y2 + h2 == y1:
        wy = float(y1 + h1 if y1 + h1 == y2 else y1)
        lo = max(x1, x2)
        hi = min(x1 + w1, x2 + w2)
        if hi - lo >= 2:
            return ("H", wy, float(lo), float(hi))
    return None


@register_domain
class FloorPlansGenerator(DomainGenerator):
    domain_name = "floorplans"
    display_name = "2D Architectural Floor Plans"
    description = "Irregular BSP 2D architectural blueprints with proportional room areas, door-swing arcs, North compass, and Red Zones."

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
            total_w, total_h, target_rooms, extra_prob = 16, 10, 6, 0.25
        elif difficulty == "medium":
            total_w, total_h, target_rooms, extra_prob = 18, 12, 8, 0.30
        else:
            total_w, total_h, target_rooms, extra_prob = 20, 13, 10, 0.35

        rects = _bsp_partition(rng, total_w, total_h, target_rooms)
        room_names = rng.sample(facility["rooms"], len(rects))
        room_rects: dict[str, tuple[int, int, int, int]] = dict(zip(room_names, rects))

        # Find all geometrically adjacent shared walls
        shared_walls: dict[tuple[str, str], tuple[str, float, float, float]] = {}
        geo_adj: dict[str, list[str]] = {n: [] for n in room_names}
        for i in range(len(room_names)):
            for j in range(i + 1, len(room_names)):
                a, b = sorted([room_names[i], room_names[j]])
                wall = _shared_wall(room_rects[a], room_rects[b])
                if wall is not None:
                    shared_walls[(a, b)] = wall
                    geo_adj[a].append(b)
                    geo_adj[b].append(a)

        # Build connected doorway spanning tree + extra doors
        doors = self._build_doors(rng, room_names, geo_adj, extra_prob)
        adj: dict[str, set[str]] = {n: set() for n in room_names}
        for a, b in doors:
            adj[a].add(b)
            adj[b].add(a)

        q_info, red_zones, highlight_pair = self._build_question(
            rng=rng,
            difficulty=difficulty,
            room_names=room_names,
            room_rects=room_rects,
            adj=adj,
        )

        self._render_floorplan(
            image_path=image_path,
            total_w=total_w,
            total_h=total_h,
            room_rects=room_rects,
            shared_walls=shared_walls,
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
            variant=f"bsp_{len(room_names)}rm:{q_info['q_type']}",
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
                "layout_type": "bsp_irregular",
                "bounds_m": [total_w, total_h],
                "rooms": {
                    name: {
                        "x": x,
                        "y": y,
                        "width_m": w,
                        "height_m": h,
                        "area_sqm": w * h,
                    }
                    for name, (x, y, w, h) in room_rects.items()
                },
                "doors": [list(pair) for pair in sorted(doors)],
                "red_zones": sorted(red_zones),
            },
            metadata={"theme": theme["name"], "n_rooms": len(room_names), "n_doors": len(doors)},
        )

    @staticmethod
    def _build_doors(
        rng: Any,
        room_names: list[str],
        geo_adj: dict[str, list[str]],
        extra_prob: float,
    ) -> set[tuple[str, str]]:
        start = room_names[0]
        visited = {start}
        stack = [start]
        doors: set[tuple[str, str]] = set()
        while stack:
            curr = stack[-1]
            unvisited = [nb for nb in geo_adj[curr] if nb not in visited]
            if unvisited:
                nxt = rng.choice(unvisited)
                visited.add(nxt)
                doors.add(tuple(sorted([curr, nxt])))
                stack.append(nxt)
            else:
                stack.pop()

        for a in room_names:
            for b in geo_adj[a]:
                pair = tuple(sorted([a, b]))
                if pair not in doors and rng.random() < extra_prob:
                    doors.add(pair)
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
        room_rects: dict[str, tuple[int, int, int, int]],
        adj: dict[str, set[str]],
    ) -> tuple[dict[str, Any], set[str], tuple[str, str] | None]:
        areas = {n: room_rects[n][2] * room_rects[n][3] for n in room_names}

        if difficulty == "easy":
            q_type = rng.choice(["door_count", "largest_area"])
            # Only ask largest_area if there is a strict unique maximum
            max_area = max(areas.values())
            max_rooms = [n for n in room_names if areas[n] == max_area]
            if q_type == "largest_area" and len(max_rooms) == 1:
                return (
                    {
                        "q_type": "largest_area",
                        "skill": "spatial_area_comparison",
                        "question": "Which room has the largest floor area (width x height in m²)?",
                        "answer_type": "choice",
                        "ground_truth": max_rooms[0],
                        "choices": list(room_names),
                        "format_hint": f"Respond with the exact room name only: {', '.join(room_names)}.",
                    },
                    set(),
                    None,
                )
            target = rng.choice(room_names)
            return (
                {
                    "q_type": "door_count",
                    "skill": "spatial_door_counting",
                    "question": f"How many green doorways connect directly to '{target}'?",
                    "answer_type": "integer",
                    "ground_truth": len(adj[target]),
                    "format_hint": "Respond with a single integer.",
                },
                set(),
                None,
            )

        if difficulty == "medium":
            q_type = rng.choice(["shortest_door_path", "adjacent_area_sum"])
            if q_type == "adjacent_area_sum":
                candidates = [n for n in room_names if len(adj[n]) >= 2]
                target = rng.choice(candidates)
                total_area = sum(areas[nb] for nb in adj[target])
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

        # Hard: shortest doorway path avoiding 1-2 Restricted Red Zones
        best_setup = None
        candidates = [(a, b) for a in room_names for b in room_names if a < b]
        rng.shuffle(candidates)
        for a, b in candidates[:45]:
            unrestricted = self._bfs_distance(adj, a, b, set())
            if unrestricted is None or unrestricted < 2:
                continue
            others = [n for n in room_names if n not in {a, b}]
            rng.shuffle(others)
            for rz in others:
                d_with_rz = self._bfs_distance(adj, a, b, {rz})
                if d_with_rz is not None and d_with_rz > unrestricted:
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
            a, b = room_names[0], room_names[-1]
            red_set = set()
            for rz in room_names[1:-1]:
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
        total_w: int,
        total_h: int,
        room_rects: dict[str, tuple[int, int, int, int]],
        shared_walls: dict[tuple[str, str], tuple[str, float, float, float]],
        doors: set[tuple[str, str]],
        red_zones: set[str],
        highlight_pair: tuple[str, str] | None,
        facility: dict[str, Any],
        theme: dict[str, str],
    ) -> None:
        fig, ax = plt.subplots(figsize=(12.2, 8.3), dpi=160)
        fig.patch.set_facecolor(theme["bg"])
        ax.set_facecolor(theme["bg"])

        # Subtle architectural 1m floor grid
        for gx in range(total_w + 1):
            ax.plot([gx, gx], [0, total_h], color="#94A3B8", alpha=0.14, linewidth=0.6, zorder=1)
        for gy in range(total_h + 1):
            ax.plot([0, total_w], [gy, gy], color="#94A3B8", alpha=0.14, linewidth=0.6, zorder=1)

        # Double-line outer structural wall frame
        outer_frame = mpatches.Rectangle(
            (-0.18, -0.18), total_w + 0.36, total_h + 0.36,
            facecolor="none", edgecolor=theme["wall"], linewidth=2.4, zorder=1
        )
        ax.add_patch(outer_frame)

        # Draw proportional irregular rooms + subtle architectural furniture silhouettes + room codes
        for r_idx, (name, (x, y, w, h)) in enumerate(room_rects.items()):
            is_red = name in red_zones
            is_endpoint = highlight_pair is not None and name in highlight_pair
            fc = theme["red"] if is_red else ("#FEF9C3" if is_endpoint else theme["room"])
            rect = mpatches.Rectangle(
                (x, y),
                w,
                h,
                facecolor=fc,
                edgecolor=theme["wall"],
                linewidth=4.0,
                hatch="///" if is_red else None,
                zorder=2,
            )
            ax.add_patch(rect)

            # Subtle interior architectural silhouette (conference table, server racks, pallets, or desks)
            if not is_red and w >= 3 and h >= 3:
                low_n = name.lower()
                if any(k in low_n for k in ("conf", "exec", "lounge")):
                    tbl = mpatches.FancyBboxPatch((x + 0.35, y + 0.35), min(1.4, w * 0.28), min(0.7, h * 0.22), boxstyle="round,pad=0.05", facecolor="#CBD5E1", edgecolor="#94A3B8", alpha=0.45, zorder=3)
                    ax.add_patch(tbl)
                elif any(k in low_n for k in ("server", "lab", "imaging", "qc")):
                    for k_i in range(3):
                        rack = mpatches.Rectangle((x + 0.28 + k_i * 0.38, y + 0.28), 0.26, 0.52, facecolor="#94A3B8", edgecolor="#64748B", alpha=0.4, zorder=3)
                        ax.add_patch(rack)
                elif any(k in low_n for k in ("dock", "pallet", "storage", "supply", "cold")):
                    for k_i in range(2):
                        pal = mpatches.Rectangle((x + 0.28 + k_i * 0.55, y + 0.28), 0.44, 0.44, facecolor="#CBD5E1", edgecolor="#64748B", alpha=0.45, hatch="xx", zorder=3)
                        ax.add_patch(pal)

            # Room code badge in top-left corner
            ax.text(
                x + 0.22, y + h - 0.24, f"RM-{101 + r_idx}",
                ha="left", va="top", fontsize=6.8, fontweight="bold", color="#64748B",
                bbox={"boxstyle": "round,pad=0.1", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.75},
                zorder=5,
            )

            sub = "RESTRICTED" if is_red else f"{w}m × {h}m"
            pill_bg = {"boxstyle": "round,pad=0.22", "facecolor": "#FFFFFF", "edgecolor": theme["red_edge"], "alpha": 0.94} if is_red else None
            fs = 10.5 if min(w, h) >= 4 else 9.0
            ax.text(
                x + w / 2,
                y + h * 0.58,
                name,
                ha="center",
                va="center",
                fontsize=fs,
                fontweight="bold",
                color=theme["red_edge"] if is_red else theme["text"],
                bbox=pill_bg,
                zorder=6,
            )
            ax.text(
                x + w / 2,
                y + h * 0.30,
                sub,
                ha="center",
                va="center",
                fontsize=8.3,
                fontweight="bold" if is_red else "normal",
                color=theme["red_edge"] if is_red else "#475569",
                bbox={"boxstyle": "round,pad=0.14", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9} if is_red else None,
                zorder=6,
            )

        # Exterior MAIN ENTRY marker on bottom-left perimeter
        ax.annotate(
            "MAIN ENTRY",
            xy=(1.5, -0.05),
            xytext=(1.5, -0.78),
            ha="center",
            va="top",
            fontsize=8.2,
            fontweight="bold",
            color="#16A34A",
            arrowprops={"arrowstyle": "-|>", "color": "#16A34A", "lw": 2.0},
            zorder=6,
        )

        # Draw green doorway openings + architectural door-swing arcs on exact shared walls
        for pair in sorted(doors):
            wall = shared_walls.get(pair)
            if not wall:
                continue
            orient, coord, seg_lo, seg_hi = wall
            mid = (seg_lo + seg_hi) / 2.0
            half_door = min(0.65, (seg_hi - seg_lo) * 0.32)
            if orient == "V":
                ax.plot([coord, coord], [mid - half_door, mid + half_door], color=theme["bg"], linewidth=7.5, zorder=3)
                ax.plot([coord, coord], [mid - half_door, mid + half_door], color=theme["door"], linewidth=4.0, zorder=4)
                arc = mpatches.Arc(
                    (coord, mid - half_door), half_door * 2, half_door * 2,
                    angle=0, theta1=0, theta2=90, color=theme["door"], linewidth=1.2, linestyle="--", zorder=4
                )
                ax.add_patch(arc)
                ax.scatter([coord], [mid], color=theme["door"], s=32, zorder=5)
            else:
                ax.plot([mid - half_door, mid + half_door], [coord, coord], color=theme["bg"], linewidth=7.5, zorder=3)
                ax.plot([mid - half_door, mid + half_door], [coord, coord], color=theme["door"], linewidth=4.0, zorder=4)
                arc = mpatches.Arc(
                    (mid - half_door, coord), half_door * 2, half_door * 2,
                    angle=0, theta1=0, theta2=90, color=theme["door"], linewidth=1.2, linestyle="--", zorder=4
                )
                ax.add_patch(arc)
                ax.scatter([mid], [coord], color=theme["door"], s=32, zorder=5)

        # Architectural North compass & scale bar
        top_y = total_h + 0.65
        ax.annotate(
            "N",
            xy=(total_w - 0.5, top_y + 0.65),
            xytext=(total_w - 0.5, top_y - 0.15),
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color=theme["text"],
            arrowprops={"arrowstyle": "-|>", "color": theme["text"], "lw": 1.8},
            zorder=6,
        )
        ax.plot([0.2, 5.2], [top_y, top_y], color=theme["text"], linewidth=2.4, zorder=6)
        ax.plot([0.2, 0.2], [top_y - 0.15, top_y + 0.15], color=theme["text"], linewidth=1.8, zorder=6)
        ax.plot([5.2, 5.2], [top_y - 0.15, top_y + 0.15], color=theme["text"], linewidth=1.8, zorder=6)
        ax.text(2.7, top_y + 0.22, "Scale: 5m (1 grid = 1m)", ha="center", va="bottom", fontsize=8.8, color=theme["text"], fontweight="bold")

        ax.set_xlim(-0.6, total_w + 0.6)
        ax.set_ylim(-0.9, total_h + 1.55)
        ax.set_aspect("equal")
        ax.axis("off")

        legend_items = [
            mpatches.Patch(facecolor=theme["wall"], label="Solid Wall"),
            mpatches.Patch(facecolor=theme["door"], label="Open Doorway"),
        ]
        if red_zones:
            legend_items.append(mpatches.Patch(facecolor=theme["red"], edgecolor=theme["red_edge"], hatch="///", label="Restricted Red Zone"))
        ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.05), ncol=len(legend_items), frameon=True)
        ax.set_title(facility["title"], fontsize=14, fontweight="bold", color=theme["text"], pad=10)

        plt.tight_layout()
        fig.savefig(image_path, dpi=130, facecolor=theme["bg"], bbox_inches="tight")
        plt.close(fig)
