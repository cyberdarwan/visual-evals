"""Domain 4: Enterprise UI / Web Screens with Subtle Visual & Data Defects."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from src.domains.base import DomainGenerator, register_domain
from src.schema import Difficulty, VisualTask

UI_THEMES = [
    {
        "name": "saas_light",
        "bg": "#F1F5F9",
        "card": "#FFFFFF",
        "header": "#0F172A",
        "header_fg": "#FFFFFF",
        "fg": "#0F172A",
        "muted": "#64748B",
        "border": "#CBD5E1",
        "accent": "#2563EB",
        "row_alt": "#F8FAFC",
    },
    {
        "name": "fintech_navy",
        "bg": "#EFF6FF",
        "card": "#FFFFFF",
        "header": "#1E3A8A",
        "header_fg": "#FFFFFF",
        "fg": "#1E293B",
        "muted": "#475569",
        "border": "#BFDBFE",
        "accent": "#0284C7",
        "row_alt": "#F0F9FF",
    },
    {
        "name": "slate_dark",
        "bg": "#0F172A",
        "card": "#1E293B",
        "header": "#020617",
        "header_fg": "#F8FAFC",
        "fg": "#F8FAFC",
        "muted": "#94A3B8",
        "border": "#334155",
        "accent": "#38BDF8",
        "row_alt": "#17253B",
    },
]

APP_TITLES = [
    ("CloudBill Pro", "Monthly Invoice Verification", "INV"),
    ("SupplyOps Portal", "Purchase Order & Stock Audit", "PO"),
    ("LedgerFlow", "Enterprise Billing Console", "ORD"),
]

ITEMS = [
    "API Compute Cluster",
    "Dedicated GPU Node",
    "Cold Storage Tier",
    "Enterprise SSO Seat",
    "Managed Postgres DB",
    "Edge CDN Bandwidth",
    "Audit Log Retention",
    "Support SLA Add-on",
]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


@register_domain
class UIScreensGenerator(DomainGenerator):
    domain_name = "ui_screens"
    display_name = "UI / Web Screens with Subtle Bugs"
    description = "Programmatically rendered SaaS invoices and dashboards containing subtle arithmetic, badge logic, or visual overlap defects."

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

        theme = rng.choice(UI_THEMES)
        app_name, subtitle, prefix = rng.choice(APP_TITLES)

        n_rows = 4 if difficulty == "easy" else (5 if difficulty == "medium" else 6)
        item_names = rng.sample(ITEMS, n_rows)
        base_id = rng.randint(101, 450)

        rows: list[dict[str, Any]] = []
        for i, item in enumerate(item_names):
            qty = rng.randint(2, 12)
            unit_price = rng.choice([15, 20, 25, 30, 40, 50, 60, 75, 80, 100])
            subtotal = qty * unit_price
            rows.append(
                {
                    "id": f"{prefix}-{base_id + i}",
                    "item": item,
                    "qty": qty,
                    "unit_price": unit_price,
                    "displayed_subtotal": subtotal,
                    "true_subtotal": subtotal,
                    "status": "PAID" if subtotal > 0 else "PENDING",
                    "badge_color": "#16A34A",
                }
            )

        true_total = sum(r["true_subtotal"] for r in rows)
        displayed_total = true_total
        defect_type = "none"
        defect_row_id: str | None = None
        overlap_bug = False

        if difficulty == "easy":
            q_type = rng.choice(["total_consistency_check", "row_subtotal_lookup", "highest_subtotal_row"])
            if q_type == "total_consistency_check":
                has_bug = rng.choice([True, False])
                if has_bug:
                    defect_type = "math_mismatch"
                    delta = rng.choice([-150, -100, 100, 200, 250])
                    displayed_total = max(50, true_total + delta)
                q_info = {
                    "q_type": q_type,
                    "skill": "ui_data_verification",
                    "question": "Is the displayed 'Grand Total' at the bottom equal to the exact sum of all row Subtotals? Answer Yes or No.",
                    "answer_type": "yes_no",
                    "ground_truth": "No" if has_bug else "Yes",
                    "format_hint": "Respond with Yes or No only.",
                }
            elif q_type == "row_subtotal_lookup":
                target = rng.choice(rows)
                q_info = {
                    "q_type": q_type,
                    "skill": "ui_table_extraction",
                    "question": f"What is the displayed Subtotal (in USD) for row {target['id']} ({target['item']})?",
                    "answer_type": "integer",
                    "ground_truth": target["displayed_subtotal"],
                    "format_hint": "Respond with a single integer (no $ sign or commas).",
                }
            else:
                # Guarantee strict maximum row subtotal
                best = max(rows, key=lambda r: r["displayed_subtotal"])
                second = max(r["displayed_subtotal"] for r in rows if r["id"] != best["id"])
                if best["displayed_subtotal"] <= second:
                    best["qty"] += 5
                    best["true_subtotal"] = best["qty"] * best["unit_price"]
                    best["displayed_subtotal"] = best["true_subtotal"]
                    true_total = sum(r["true_subtotal"] for r in rows)
                    displayed_total = true_total
                row_ids = [r["id"] for r in rows]
                q_info = {
                    "q_type": "highest_subtotal_row",
                    "skill": "ui_table_comparison",
                    "question": "Which Row ID has the highest displayed Subtotal in the table?",
                    "answer_type": "choice",
                    "ground_truth": best["id"],
                    "choices": row_ids,
                    "format_hint": f"Respond with the exact Row ID only: {', '.join(row_ids)}.",
                }

        elif difficulty == "medium":
            q_type = rng.choice(["find_bad_row_id", "filtered_status_sum", "grand_total_discrepancy"])
            if q_type == "find_bad_row_id":
                defect_type = "row_math_mismatch"
                bad_idx = rng.randrange(n_rows)
                bad_row = rows[bad_idx]
                delta = rng.choice([-60, -40, 40, 50, 80, 100])
                bad_row["displayed_subtotal"] = max(10, bad_row["true_subtotal"] + delta)
                displayed_total = sum(r["displayed_subtotal"] for r in rows)
                defect_row_id = bad_row["id"]
                row_ids = [r["id"] for r in rows]
                q_info = {
                    "q_type": q_type,
                    "skill": "ui_table_cross_checking",
                    "question": "Exactly one row in the table has an incorrect Subtotal (Qty × Unit Price ≠ Subtotal). Which Row ID is incorrect?",
                    "answer_type": "choice",
                    "ground_truth": defect_row_id,
                    "choices": row_ids,
                    "format_hint": f"Respond with the exact Row ID only: {', '.join(row_ids)}.",
                }
            elif q_type == "filtered_status_sum":
                # Mix PAID and PENDING badges across rows
                pending_indices = set(rng.sample(range(n_rows), k=rng.choice([2, 3])))
                for i, r in enumerate(rows):
                    if i in pending_indices:
                        r["status"] = "PENDING"
                        r["badge_color"] = "#D97706"
                target_status = rng.choice(["PAID", "PENDING"])
                ans = sum(r["displayed_subtotal"] for r in rows if r["status"] == target_status)
                q_info = {
                    "q_type": q_type,
                    "skill": "ui_conditional_aggregation",
                    "question": f"What is the combined Subtotal (USD) of all rows with Status '{target_status}'?",
                    "answer_type": "integer",
                    "ground_truth": ans,
                    "format_hint": "Respond with a single integer (no $ sign or commas).",
                }
            else:
                defect_type = "math_mismatch"
                diff_amt = rng.choice([75, 120, 150, 225, 300])
                sign = rng.choice([-1, 1])
                displayed_total = max(50, true_total + sign * diff_amt)
                actual_diff = abs(displayed_total - true_total)
                q_info = {
                    "q_type": "grand_total_discrepancy",
                    "skill": "ui_arithmetic_audit",
                    "question": "The displayed Grand Total does not match the sum of the row Subtotals. By how many USD (absolute difference) is the Grand Total off?",
                    "answer_type": "integer",
                    "ground_truth": actual_diff,
                    "format_hint": "Respond with a single positive integer (no $ sign).",
                }

        else:
            q_type = rng.choice(["classify_ui_defect", "corrected_grand_total"])
            if q_type == "corrected_grand_total":
                defect_type = "row_and_total_mismatch"
                bad_idx = rng.randrange(n_rows)
                bad_row = rows[bad_idx]
                delta = rng.choice([-80, -50, 60, 120])
                bad_row["displayed_subtotal"] = max(10, bad_row["true_subtotal"] + delta)
                displayed_total = sum(r["displayed_subtotal"] for r in rows)
                defect_row_id = bad_row["id"]
                q_info = {
                    "q_type": q_type,
                    "skill": "ui_multi_step_reconciliation",
                    "question": (
                        "One row in this table has a miscalculated Subtotal (Qty × Unit Price ≠ Subtotal), "
                        "causing the Grand Total to be wrong. What should the TRUE corrected Grand Total (USD) be?"
                    ),
                    "answer_type": "integer",
                    "ground_truth": true_total,
                    "format_hint": "Respond with a single integer (no $ sign or commas).",
                }
            else:
                defect_type = rng.choice(["overlap", "clipped_text", "math_mismatch", "badge_error", "none"])
                if defect_type == "overlap":
                    overlap_bug = True
                elif defect_type == "math_mismatch":
                    delta = rng.choice([-120, -80, 90, 150])
                    displayed_total = max(50, true_total + delta)
                elif defect_type == "badge_error":
                    bad_idx = rng.randrange(n_rows)
                    rows[bad_idx]["qty"] = 0
                    rows[bad_idx]["true_subtotal"] = 0
                    rows[bad_idx]["displayed_subtotal"] = 0
                    rows[bad_idx]["status"] = "PAID"
                    rows[bad_idx]["badge_color"] = "#16A34A"
                    true_total = sum(r["true_subtotal"] for r in rows)
                    displayed_total = true_total
                    defect_row_id = rows[bad_idx]["id"]

                q_info = {
                    "q_type": "classify_ui_defect",
                    "skill": "ui_visual_and_logic_qa",
                    "question": (
                        f"Audit this {app_name} screen for defects. Possible categories:\n"
                        "- 'overlap': text visibly overlaps/collides inside a KPI card\n"
                        "- 'clipped_text': the top-right Export button text is truncated/clipped outside its button box\n"
                        "- 'math_mismatch': the Grand Total does not equal the sum of row Subtotals\n"
                        "- 'badge_error': a row with Qty=0 and Subtotal=$0 is incorrectly marked with a green PAID badge\n"
                        "- 'none': no visual or data defect is present\n"
                        "Which single category applies to this screen?"
                    ),
                    "answer_type": "choice",
                    "ground_truth": defect_type,
                    "choices": ["overlap", "clipped_text", "math_mismatch", "badge_error", "none"],
                    "format_hint": "Respond with exactly one of: overlap, clipped_text, math_mismatch, badge_error, none.",
                }

        self._render_ui(
            image_path=image_path,
            theme=theme,
            app_name=app_name,
            subtitle=subtitle,
            rows=rows,
            displayed_total=displayed_total,
            overlap_bug=overlap_bug,
            clipped_bug=(defect_type == "clipped_text"),
        )

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"{theme['name']}:{defect_type}",
            reasoning_skill=q_info["skill"],
            image_path=str(image_path),
            question=q_info["question"],
            answer_type=q_info["answer_type"],
            ground_truth=str(q_info["ground_truth"]),
            answer_format_hint=q_info["format_hint"],
            numeric_tolerance=0.0,
            choices=q_info.get("choices", []),
            scene_graph={
                "theme": theme["name"],
                "app_name": app_name,
                "defect_type": defect_type,
                "defect_row_id": defect_row_id,
                "true_total": true_total,
                "displayed_total": displayed_total,
                "rows": rows,
            },
            metadata={"n_rows": n_rows, "overlap_bug": overlap_bug, "clipped_bug": defect_type == "clipped_text"},
        )

    def _render_ui(
        self,
        image_path: Path,
        theme: dict[str, str],
        app_name: str,
        subtitle: str,
        rows: list[dict[str, Any]],
        displayed_total: int,
        overlap_bug: bool,
        clipped_bug: bool = False,
    ) -> None:
        W, H = 1280, 760
        SIDEBAR_W = 190
        img = Image.new("RGB", (W, H), theme["bg"])
        draw = ImageDraw.Draw(img)

        f_title = _load_font(24, bold=True)
        f_sub = _load_font(15, bold=False)
        f_kpi_lbl = _load_font(14, bold=False)
        f_kpi_val = _load_font(26, bold=True)
        f_th = _load_font(15, bold=True)
        f_td = _load_font(15, bold=False)
        f_td_bold = _load_font(15, bold=True)
        f_badge = _load_font(12, bold=True)

        # Left SaaS Sidebar
        draw.rectangle([0, 0, SIDEBAR_W, H], fill=theme["header"])
        draw.text((22, 22), app_name, fill=theme["header_fg"], font=_load_font(20, bold=True))
        nav_items = ["Overview", "Invoices", "Audits", "Reports", "Settings"]
        for i, nav in enumerate(nav_items):
            ny = 96 + i * 48
            if nav == "Invoices":
                draw.rounded_rectangle([14, ny - 6, SIDEBAR_W - 14, ny + 32], radius=8, fill=theme["accent"])
                draw.text((28, ny + 4), nav, fill="#FFFFFF", font=f_td_bold)
            else:
                draw.text((28, ny + 4), nav, fill="#94A3B8", font=f_td)
        draw.text((22, H - 36), "v2.4 Enterprise", fill="#64748B", font=f_badge)

        # Top workspace header bar
        main_x = SIDEBAR_W + 28
        draw.rectangle([SIDEBAR_W, 0, W, 74], fill=theme["card"])
        draw.line([SIDEBAR_W, 74, W, 74], fill=theme["border"], width=2)
        draw.text((main_x, 16), subtitle, fill=theme["fg"], font=f_title)
        draw.text((main_x, 46), "Automated Financial Reconciliation Console", fill=theme["muted"], font=f_sub)

        # Export CTA button (with deliberate clipped_text defect when clipped_bug=True)
        if clipped_bug:
            draw.rounded_rectangle([W - 115, 20, W - 28, 54], radius=8, fill=theme["accent"])
            draw.text((W - 108, 28), "Export CSV Report...", fill="#FFFFFF", font=f_td_bold)
        else:
            draw.rounded_rectangle([W - 175, 20, W - 28, 54], radius=8, fill=theme["accent"])
            draw.text((W - 150, 28), "Export CSV", fill="#FFFFFF", font=f_td_bold)

        # 3 KPI summary cards
        card_y1, card_y2 = 98, 204
        avail_w = W - main_x - 28
        gap = 24
        card_w = (avail_w - 2 * gap) // 3
        kpis = [
            ("Active Line Items", str(len(rows))),
            ("Billing Cycle", "Nov 2026"),
            ("Displayed Grand Total", f"${displayed_total:,}"),
        ]
        for i, (lbl, val) in enumerate(kpis):
            cx1 = main_x + i * (card_w + gap)
            cx2 = cx1 + card_w
            draw.rounded_rectangle([cx1, card_y1, cx2, card_y2], radius=12, fill=theme["card"], outline=theme["border"], width=2)
            draw.text((cx1 + 20, card_y1 + 16), lbl, fill=theme["muted"], font=f_kpi_lbl)
            if overlap_bug and i == 1:
                draw.text((cx1 + 20, card_y1 + 50), val, fill=theme["fg"], font=f_kpi_val)
                draw.text((cx1 + 42, card_y1 + 54), "SYNC_ERR_OVERFLOW", fill="#DC2626", font=f_kpi_val)
            else:
                draw.text((cx1 + 20, card_y1 + 50), val, fill=theme["fg"], font=f_kpi_val)

        # Main table container
        tx1, ty1, tx2, ty2 = main_x, 228, W - 28, 646
        draw.rounded_rectangle([tx1, ty1, tx2, ty2], radius=12, fill=theme["card"], outline=theme["border"], width=2)

        # Table header
        draw.rectangle([tx1 + 2, ty1 + 2, tx2 - 2, ty1 + 52], fill=theme["row_alt"])
        draw.line([tx1, ty1 + 52, tx2, ty1 + 52], fill=theme["border"], width=2)
        col_x = [tx1 + 22, tx1 + 140, tx1 + 470, tx1 + 585, tx1 + 740, tx1 + 900]
        headers = ["Row ID", "Line Item Description", "Qty", "Unit Price", "Subtotal", "Status"]
        for hx, htext in zip(col_x, headers):
            draw.text((hx, ty1 + 17), htext, fill=theme["muted"], font=f_th)

        # Table rows
        row_h = 56
        for idx, r in enumerate(rows):
            ry = ty1 + 56 + idx * row_h
            if idx % 2 == 1:
                draw.rectangle([tx1 + 2, ry, tx2 - 2, ry + row_h], fill=theme["row_alt"])
            draw.line([tx1, ry + row_h, tx2, ry + row_h], fill=theme["border"], width=1)

            draw.text((col_x[0], ry + 18), r["id"], fill=theme["accent"], font=f_td_bold)
            draw.text((col_x[1], ry + 18), r["item"], fill=theme["fg"], font=f_td)
            draw.text((col_x[2], ry + 18), str(r["qty"]), fill=theme["fg"], font=f_td)
            draw.text((col_x[3], ry + 18), f"${r['unit_price']:,}", fill=theme["fg"], font=f_td)
            draw.text((col_x[4], ry + 18), f"${r['displayed_subtotal']:,}", fill=theme["fg"], font=f_td_bold)

            bx1, by1, bx2, by2 = col_x[5], ry + 14, col_x[5] + 90, ry + 42
            draw.rounded_rectangle([bx1, by1, bx2, by2], radius=12, fill=r["badge_color"])
            draw.text((bx1 + 20, by1 + 7), r["status"], fill="#FFFFFF", font=f_badge)

        # Footer total bar
        fy1, fy2 = 668, 732
        draw.rounded_rectangle([main_x, fy1, W - 28, fy2], radius=10, fill=theme["card"], outline=theme["accent"], width=2)
        draw.text((main_x + 22, fy1 + 21), "Audit Summary — All figures in USD", fill=theme["muted"], font=f_sub)
        draw.text((W - 330, fy1 + 18), f"Grand Total:  ${displayed_total:,}", fill=theme["fg"], font=f_title)

        img.save(image_path, format="PNG")
