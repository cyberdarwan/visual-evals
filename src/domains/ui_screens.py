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
    "Zero-Trust VPN Gateway",
    "KMS Hardware Encryption",
    "Real-Time SIEM Stream",
    "Multi-Region Failover",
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

        # Rotate across 3 distinct enterprise UI archetypes for rich visual diversity
        archetype_roll = (task_index + rng.randint(0, 2)) % 3
        if archetype_roll == 1:
            return self._generate_analytics_dashboard(rng, seed, difficulty, task_id, image_path, theme)
        if archetype_roll == 2:
            return self._generate_checkout_modal(rng, seed, difficulty, task_id, image_path, theme)

        n_rows = 4 if difficulty == "easy" else (5 if difficulty == "medium" else 10)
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
        redacted_row_idx: int | None = None,
    ) -> None:
        dense = len(rows) > 6
        W, H = 1360, (920 if dense else 800)
        CHROME_H = 42
        SIDEBAR_W = 196
        img = Image.new("RGB", (W, H), theme["bg"])
        draw = ImageDraw.Draw(img)

        f_title = _load_font(22, bold=True)
        f_sub = _load_font(14, bold=False)
        f_kpi_lbl = _load_font(13, bold=False)
        f_kpi_val = _load_font(24, bold=True)
        f_th = _load_font(14, bold=True)
        f_td = _load_font(14 if not dense else 13, bold=False)
        f_td_bold = _load_font(14 if not dense else 13, bold=True)
        f_badge = _load_font(11, bold=True)

        # Authentic Browser / Window Chrome Bar
        draw.rectangle([0, 0, W, CHROME_H], fill="#1E293B")
        for idx_dot, col_dot in enumerate(["#EF4444", "#F59E0B", "#22C55E"]):
            cx = 20 + idx_dot * 20
            draw.ellipse([cx - 6, CHROME_H // 2 - 6, cx + 6, CHROME_H // 2 + 6], fill=col_dot)
        draw.rounded_rectangle([110, 8, W - 260, CHROME_H - 8], radius=6, fill="#0F172A", outline="#334155", width=1)
        slug = app_name.lower().replace(" ", "")
        draw.text((126, 13), f"https://app.{slug}.io/enterprise/audit/fy26-q4", fill="#94A3B8", font=_load_font(12))
        draw.ellipse([W - 44, 9, W - 18, 35], fill=theme["accent"])
        draw.text((W - 38, 15), "AD", fill="#FFFFFF", font=_load_font(11, bold=True))

        # Left SaaS Sidebar
        draw.rectangle([0, CHROME_H, SIDEBAR_W, H], fill=theme["header"])
        draw.text((22, CHROME_H + 20), app_name, fill=theme["header_fg"], font=_load_font(19, bold=True))
        nav_items = ["Overview", "Invoices", "Audits", "Reports", "Compliance", "Settings"]
        for i, nav in enumerate(nav_items):
            ny = CHROME_H + 86 + i * 44
            if nav == "Invoices":
                draw.rounded_rectangle([14, ny - 6, SIDEBAR_W - 14, ny + 30], radius=8, fill=theme["accent"])
                draw.text((28, ny + 4), nav, fill="#FFFFFF", font=f_td_bold)
            else:
                draw.text((28, ny + 4), nav, fill="#94A3B8", font=f_td)
        draw.text((22, H - 32), "Enterprise v3.2", fill="#64748B", font=f_badge)

        # Top workspace header bar
        main_x = SIDEBAR_W + 28
        top_y = CHROME_H
        draw.rectangle([SIDEBAR_W, top_y, W, top_y + 70], fill=theme["card"])
        draw.line([SIDEBAR_W, top_y + 70, W, top_y + 70], fill=theme["border"], width=2)
        draw.text((main_x, top_y + 14), subtitle, fill=theme["fg"], font=f_title)
        draw.text((main_x, top_y + 42), "Automated Financial Reconciliation Console  ·  Filter: FY26-Q4", fill=theme["muted"], font=f_sub)

        # Search pill + Export CTA button
        draw.rounded_rectangle([W - 415, top_y + 18, W - 195, top_y + 52], radius=8, fill=theme["row_alt"], outline=theme["border"], width=1)
        draw.text((W - 400, top_y + 27), "Search row ID or SKU...", fill=theme["muted"], font=_load_font(13))

        if clipped_bug:
            draw.rounded_rectangle([W - 115, top_y + 18, W - 28, top_y + 52], radius=8, fill=theme["accent"])
            draw.text((W - 108, top_y + 26), "Export CSV Report...", fill="#FFFFFF", font=f_td_bold)
        else:
            draw.rounded_rectangle([W - 175, top_y + 18, W - 28, top_y + 52], radius=8, fill=theme["accent"])
            draw.text((W - 150, top_y + 26), "Export CSV", fill="#FFFFFF", font=f_td_bold)

        # 3 KPI summary cards
        card_y1, card_y2 = top_y + 90, top_y + 186
        avail_w = W - main_x - 28
        gap = 22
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
            draw.text((cx1 + 20, card_y1 + 14), lbl, fill=theme["muted"], font=f_kpi_lbl)
            if overlap_bug and i == 1:
                draw.text((cx1 + 20, card_y1 + 46), val, fill=theme["fg"], font=f_kpi_val)
                draw.text((cx1 + 42, card_y1 + 50), "SYNC_ERR_OVERFLOW", fill="#DC2626", font=f_kpi_val)
            else:
                draw.text((cx1 + 20, card_y1 + 46), val, fill=theme["fg"], font=f_kpi_val)

        # Main table container
        tx1, ty1, tx2, ty2 = main_x, card_y2 + 20, W - 28, H - 92
        draw.rounded_rectangle([tx1, ty1, tx2, ty2], radius=12, fill=theme["card"], outline=theme["border"], width=2)

        # Table header
        draw.rectangle([tx1 + 2, ty1 + 2, tx2 - 2, ty1 + 46], fill=theme["row_alt"])
        draw.line([tx1, ty1 + 46, tx2, ty1 + 46], fill=theme["border"], width=2)
        col_x = [tx1 + 22, tx1 + 145, tx1 + 490, tx1 + 610, tx1 + 775, tx1 + 945]
        headers = ["Row ID", "Line Item Description", "Qty", "Unit Price", "Subtotal", "Status"]
        for hx, htext in zip(col_x, headers):
            draw.text((hx, ty1 + 15), htext, fill=theme["muted"], font=f_th)

        # Table rows
        row_h = 44 if dense else 54
        for idx, r in enumerate(rows):
            ry = ty1 + 50 + idx * row_h
            if idx % 2 == 1:
                draw.rectangle([tx1 + 2, ry, tx2 - 2, ry + row_h], fill=theme["row_alt"])
            draw.line([tx1, ry + row_h, tx2, ry + row_h], fill=theme["border"], width=1)

            ty_txt = ry + (13 if dense else 17)
            draw.text((col_x[0], ty_txt), r["id"], fill=theme["accent"], font=f_td_bold)
            draw.text((col_x[1], ty_txt), r["item"], fill=theme["fg"], font=f_td)
            draw.text((col_x[2], ty_txt), str(r["qty"]), fill=theme["fg"], font=f_td)
            draw.text((col_x[3], ty_txt), f"${r['unit_price']:,}", fill=theme["fg"], font=f_td)
            if redacted_row_idx is not None and idx == redacted_row_idx:
                draw.rounded_rectangle([col_x[4] - 4, ry + 8, col_x[4] + 115, ry + row_h - 8], radius=6, fill="#0F172A")
                draw.text((col_x[4] + 8, ty_txt), "[REDACTED]", fill="#F87171", font=f_badge)
            else:
                draw.text((col_x[4], ty_txt), f"${r['displayed_subtotal']:,}", fill=theme["fg"], font=f_td_bold)

            bx1, by1, bx2, by2 = col_x[5], ry + (9 if dense else 14), col_x[5] + 88, ry + row_h - (9 if dense else 14)
            draw.rounded_rectangle([bx1, by1, bx2, by2], radius=10, fill=r["badge_color"])
            draw.text((bx1 + 18, by1 + 6), r["status"], fill="#FFFFFF", font=f_badge)

        # Footer total bar
        fy1, fy2 = H - 74, H - 16
        draw.rounded_rectangle([main_x, fy1, W - 28, fy2], radius=10, fill=theme["card"], outline=theme["accent"], width=2)
        draw.text((main_x + 22, fy1 + 20), "Audit Summary — All figures in USD", fill=theme["muted"], font=f_sub)
        draw.text((W - 340, fy1 + 17), f"Grand Total:  ${displayed_total:,}", fill=theme["fg"], font=f_title)

        img.save(image_path, format="PNG")

    def _generate_analytics_dashboard(
        self,
        rng: Any,
        seed: int,
        difficulty: Difficulty,
        task_id: str,
        image_path: Path,
        theme: dict[str, str],
    ) -> VisualTask:
        """Archetype 2: Executive Analytics Dashboard (KPI cards + embedded daily bar chart + alerts)."""
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        signups = [rng.randint(4, 18) * 10 for _ in days]
        true_weekly = sum(signups)

        # Guarantee strict peak day
        peak_i = max(range(len(days)), key=lambda i: signups[i])
        for i in range(len(days)):
            if i != peak_i and signups[i] >= signups[peak_i]:
                signups[peak_i] += 20
        true_weekly = sum(signups)

        has_kpi_bug = (difficulty != "easy") or rng.choice([True, False])
        displayed_weekly = true_weekly + (rng.choice([-60, -40, 50, 80]) if has_kpi_bug else 0)

        W, H = 1280, 760
        SIDEBAR_W = 190
        img = Image.new("RGB", (W, H), theme["bg"])
        draw = ImageDraw.Draw(img)

        f_title = _load_font(24, bold=True)
        f_sub = _load_font(15)
        f_lbl = _load_font(14)
        f_val = _load_font(26, bold=True)
        f_td = _load_font(14)
        f_bold = _load_font(15, bold=True)

        # Sidebar
        draw.rectangle([0, 0, SIDEBAR_W, H], fill=theme["header"])
        draw.text((22, 22), "MetricPulse", fill=theme["header_fg"], font=_load_font(20, bold=True))
        for i, nav in enumerate(["Overview", "Analytics", "Alerts", "Billing", "Settings"]):
            ny = 96 + i * 48
            if nav == "Analytics":
                draw.rounded_rectangle([14, ny - 6, SIDEBAR_W - 14, ny + 32], radius=8, fill=theme["accent"])
                draw.text((28, ny + 4), nav, fill="#FFFFFF", font=f_bold)
            else:
                draw.text((28, ny + 4), nav, fill="#94A3B8", font=f_td)

        main_x = SIDEBAR_W + 28
        draw.rectangle([SIDEBAR_W, 0, W, 74], fill=theme["card"])
        draw.line([SIDEBAR_W, 74, W, 74], fill=theme["border"], width=2)
        draw.text((main_x, 16), "Executive Growth & Incident Dashboard", fill=theme["fg"], font=f_title)
        draw.text((main_x, 46), "Weekly User Signups & Telemetry Health", fill=theme["muted"], font=f_sub)

        # 4 KPI cards
        avail_w = W - main_x - 28
        gap = 18
        cw = (avail_w - 3 * gap) // 4
        kpis = [
            ("Total Weekly Signups", f"{displayed_weekly:,}"),
            ("Peak Day", days[peak_i]),
            ("Conversion Rate", f"{rng.randint(3, 9)}.{rng.randint(1, 8)}%"),
            ("Active Alerts", "2"),
        ]
        for i, (lbl, val) in enumerate(kpis):
            cx1 = main_x + i * (cw + gap)
            draw.rounded_rectangle([cx1, 98, cx1 + cw, 204], radius=12, fill=theme["card"], outline=theme["border"], width=2)
            draw.text((cx1 + 18, 114), lbl, fill=theme["muted"], font=f_lbl)
            draw.text((cx1 + 18, 148), val, fill=theme["fg"], font=f_val)

        # Left Panel: Embedded Daily Signups Bar Chart Widget
        px1, py1, px2, py2 = main_x, 228, main_x + 640, 725
        draw.rounded_rectangle([px1, py1, px2, py2], radius=12, fill=theme["card"], outline=theme["border"], width=2)
        draw.text((px1 + 24, py1 + 20), "Daily New Signups (Mon - Fri)", fill=theme["fg"], font=f_bold)
        chart_base_y = py2 - 64
        chart_top_y = py1 + 88
        max_v = max(signups) + 20
        bar_w = 72
        for i, (d, v) in enumerate(zip(days, signups)):
            bx = px1 + 52 + i * 112
            bh = int((v / max_v) * (chart_base_y - chart_top_y))
            draw.rounded_rectangle([bx, chart_base_y - bh, bx + bar_w, chart_base_y], radius=6, fill=theme["accent"])
            draw.text((bx + 18, chart_base_y - bh - 24), str(v), fill=theme["fg"], font=f_bold)
            draw.text((bx + 18, chart_base_y + 12), d, fill=theme["muted"], font=f_bold)
        draw.line([px1 + 32, chart_base_y, px2 - 32, chart_base_y], fill=theme["border"], width=2)

        # Right Panel: Live System Alert Feed
        rx1, ry1, rx2, ry2 = px2 + 24, 228, W - 28, 725
        draw.rounded_rectangle([rx1, ry1, rx2, ry2], radius=12, fill=theme["card"], outline=theme["border"], width=2)
        draw.text((rx1 + 22, ry1 + 20), "Telemetry & Audit Feed", fill=theme["fg"], font=f_bold)
        alerts = [
            ("INFO", "#2563EB", "KPI cache synced 14m ago"),
            ("WARN", "#D97706", "Auth latency spiked > 220ms"),
            ("OK", "#16A34A", "Billing reconciliation complete"),
            ("WARN", "#D97706", "EU-West CDN cache miss 12%"),
        ]
        for idx, (sev, col, msg) in enumerate(alerts):
            ay = ry1 + 74 + idx * 86
            draw.rounded_rectangle([rx1 + 20, ay, rx2 - 20, ay + 68], radius=10, fill=theme["row_alt"], outline=theme["border"], width=1)
            draw.rounded_rectangle([rx1 + 32, ay + 20, rx1 + 92, ay + 46], radius=8, fill=col)
            draw.text((rx1 + 42, ay + 26), sev, fill="#FFFFFF", font=_load_font(12, bold=True))
            draw.text((rx1 + 106, ay + 25), msg, fill=theme["fg"], font=f_td)

        img.save(image_path, format="PNG")

        if difficulty == "easy":
            q = "Does the 'Total Weekly Signups' KPI card equal the exact sum of the Mon-Fri bars in the chart? Answer Yes or No."
            ans_type, gt, fmt = "yes_no", ("No" if has_kpi_bug else "Yes"), "Respond with Yes or No only."
            skill, q_type = "ui_kpi_chart_consistency", "kpi_matches_chart"
        elif difficulty == "medium":
            q = "Look at the embedded 'Daily New Signups (Mon - Fri)' bar chart. What is the TRUE total sum of all 5 daily bars?"
            ans_type, gt, fmt = "integer", str(true_weekly), "Respond with a single integer."
            skill, q_type = "ui_embedded_chart_sum", "true_weekly_sum"
        else:
            diff_abs = abs(displayed_weekly - true_weekly)
            q = (
                "The 'Total Weekly Signups' KPI card is out of sync with the Mon-Fri bar chart. "
                "What is the absolute difference between the KPI card value and the true sum of the 5 daily bars?"
            )
            ans_type, gt, fmt = "integer", str(diff_abs), "Respond with a single positive integer."
            skill, q_type = "ui_cross_widget_reconciliation", "kpi_chart_discrepancy"

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"analytics_dashboard:{q_type}",
            reasoning_skill=skill,
            image_path=str(image_path),
            question=q,
            answer_type=ans_type,
            ground_truth=gt,
            answer_format_hint=fmt,
            numeric_tolerance=0.0,
            choices=[],
            scene_graph={
                "archetype": "analytics_dashboard",
                "theme": theme["name"],
                "days": days,
                "signups": signups,
                "true_weekly": true_weekly,
                "displayed_weekly": displayed_weekly,
            },
            metadata={"archetype": "analytics_dashboard"},
        )

    def _generate_checkout_modal(
        self,
        rng: Any,
        seed: int,
        difficulty: Difficulty,
        task_id: str,
        image_path: Path,
        theme: dict[str, str],
    ) -> VisualTask:
        """Archetype 3: Order Checkout & Approval Modal (line items + % discount + shipping + final total)."""
        chosen = rng.sample(ITEMS, 3)
        cart = []
        for name in chosen:
            qty = rng.randint(1, 5)
            price = rng.choice([40, 60, 80, 100, 120, 150])
            cart.append({"item": name, "qty": qty, "unit_price": price, "line_total": qty * price})

        subtotal = sum(c["line_total"] for c in cart)
        # Ensure subtotal is divisible by 10 so 10% or 20% discount is an exact integer
        if subtotal % 10 != 0:
            cart[0]["unit_price"] += 10 - (subtotal % 10)
            cart[0]["line_total"] = cart[0]["qty"] * cart[0]["unit_price"]
            subtotal = sum(c["line_total"] for c in cart)

        discount_pct = rng.choice([10, 20])
        discount_amt = (subtotal * discount_pct) // 100
        shipping = rng.choice([15, 25, 35, 50])
        true_final = subtotal - discount_amt + shipping

        has_bug = (difficulty != "easy") or rng.choice([True, False])
        displayed_final = true_final + (rng.choice([-45, -25, 30, 60]) if has_bug else 0)

        W, H = 1200, 760
        img = Image.new("RGB", (W, H), theme["bg"])
        draw = ImageDraw.Draw(img)

        f_title = _load_font(24, bold=True)
        f_sub = _load_font(15)
        f_td = _load_font(16)
        f_bold = _load_font(16, bold=True)
        f_big = _load_font(26, bold=True)

        # Centered modal card
        mx1, my1, mx2, my2 = 160, 46, 1040, 714
        draw.rounded_rectangle([mx1, my1, mx2, my2], radius=16, fill=theme["card"], outline=theme["border"], width=2)
        draw.rectangle([mx1 + 2, my1 + 2, mx2 - 2, my1 + 78], fill=theme["header"])
        draw.text((mx1 + 32, my1 + 18), "Order Checkout & Approval", fill=theme["header_fg"], font=f_title)
        draw.text((mx1 + 32, my1 + 48), "Procurement Portal — Final Cost Verification", fill="#94A3B8", font=f_sub)

        # Cart items
        y = my1 + 104
        draw.text((mx1 + 32, y), "Item", fill=theme["muted"], font=f_bold)
        draw.text((mx1 + 440, y), "Qty", fill=theme["muted"], font=f_bold)
        draw.text((mx1 + 560, y), "Unit Price", fill=theme["muted"], font=f_bold)
        draw.text((mx1 + 720, y), "Line Total", fill=theme["muted"], font=f_bold)
        draw.line([mx1 + 28, y + 32, mx2 - 28, y + 32], fill=theme["border"], width=2)

        for idx, c in enumerate(cart):
            ry = y + 48 + idx * 58
            draw.text((mx1 + 32, ry), c["item"], fill=theme["fg"], font=f_td)
            draw.text((mx1 + 445, ry), str(c["qty"]), fill=theme["fg"], font=f_td)
            draw.text((mx1 + 565, ry), f"${c['unit_price']:,}", fill=theme["fg"], font=f_td)
            draw.text((mx1 + 725, ry), f"${c['line_total']:,}", fill=theme["fg"], font=f_bold)
            draw.line([mx1 + 28, ry + 38, mx2 - 28, ry + 38], fill=theme["border"], width=1)

        # Summary math box
        sy = my1 + 345
        draw.rounded_rectangle([mx1 + 32, sy, mx2 - 32, sy + 200], radius=12, fill=theme["row_alt"], outline=theme["border"], width=1)
        summary_lines = [
            ("Items Subtotal", f"${subtotal:,}", theme["fg"]),
            (f"Promo Discount ({discount_pct}% off Subtotal)", f"-${discount_amt:,}", "#16A34A"),
            ("Express Shipping Fee", f"+${shipping:,}", theme["fg"]),
        ]
        for i, (lbl, val, col) in enumerate(summary_lines):
            ly = sy + 22 + i * 44
            draw.text((mx1 + 58, ly), lbl, fill=theme["muted"], font=f_td)
            draw.text((mx2 - 170, ly), val, fill=col, font=f_bold)

        draw.line([mx1 + 52, sy + 150, mx2 - 52, sy + 150], fill=theme["border"], width=2)
        draw.text((mx1 + 58, sy + 162), "Displayed Final Total Due:", fill=theme["fg"], font=f_bold)
        draw.text((mx2 - 195, sy + 156), f"${displayed_final:,}", fill=theme["accent"], font=f_big)

        # Confirm button
        draw.rounded_rectangle([mx2 - 260, my2 - 74, mx2 - 32, my2 - 24], radius=10, fill=theme["accent"])
        draw.text((mx2 - 224, my2 - 58), "Approve & Pay", fill="#FFFFFF", font=f_bold)

        img.save(image_path, format="PNG")

        if difficulty == "easy":
            q = "Is the 'Displayed Final Total Due' mathematically correct (Subtotal - Promo Discount + Shipping)? Answer Yes or No."
            ans_type, gt, fmt = "yes_no", ("No" if has_bug else "Yes"), "Respond with Yes or No only."
            skill, q_type = "ui_checkout_verification", "checkout_total_check"
        else:
            q = (
                "Compute the TRUE Final Total Due (USD) from the checkout breakdown "
                "(Items Subtotal minus Promo Discount plus Express Shipping Fee). Ignore any bug in the Displayed Final Total."
            )
            ans_type, gt, fmt = "integer", str(true_final), "Respond with a single integer (no $ sign or commas)."
            skill, q_type = "ui_checkout_reconciliation", "checkout_true_total"

        return VisualTask(
            task_id=task_id,
            seed=seed,
            domain=self.domain_name,
            difficulty=difficulty,
            variant=f"checkout_modal:{q_type}",
            reasoning_skill=skill,
            image_path=str(image_path),
            question=q,
            answer_type=ans_type,
            ground_truth=gt,
            answer_format_hint=fmt,
            numeric_tolerance=0.0,
            choices=[],
            scene_graph={
                "archetype": "checkout_modal",
                "theme": theme["name"],
                "cart": cart,
                "subtotal": subtotal,
                "discount_pct": discount_pct,
                "discount_amt": discount_amt,
                "shipping": shipping,
                "true_final": true_final,
                "displayed_final": displayed_final,
            },
            metadata={"archetype": "checkout_modal"},
        )
