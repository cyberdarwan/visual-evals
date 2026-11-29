"""Deterministic Step-Level Process Verifier (Eval Pyramid Layer 4).

Checks intermediate reasoning steps (STEPS: ...) directly against each task's JSON scene_graph
to catch lucky guesses and illegal shortcuts without breaking FINAL_ANSWER grading.
"""

from __future__ import annotations

import re

from src.schema import VisualTask


def extract_steps_line(raw_text: str) -> str:
    """Leniently extract the STEPS: line from a VLM response."""
    if not raw_text:
        return ""
    matches = re.findall(r"STEPS\s*:\s*(.+)", raw_text, flags=re.IGNORECASE)
    return matches[-1].strip().strip("`\"'*.") if matches else ""


def _split_sequence(steps_str: str) -> list[str]:
    parts = re.split(r"\s*(?:->|→|=>|,|\|)\s*", steps_str)
    return [p.strip().strip("'\"`") for p in parts if p.strip()]


def verify_reasoning_process(task: VisualTask, raw_response: str) -> tuple[str, str]:
    """Verify intermediate reasoning steps against the task's scene_graph.

    Returns (status, note) where status is one of:
      - 'not_applicable': task does not require a multi-step verifiable trace
      - 'verified': every intermediate hop/entity in STEPS is legally valid
      - 'invalid_process': STEPS violates a physical wall, Red Zone, OFFLINE node, or wrong buggy row
      - 'missing_steps': multi-step task where model omitted STEPS:
    """
    sg = task.scene_graph
    if not sg or sg.get("unanswerable"):
        return "not_applicable", ""

    steps_raw = extract_steps_line(raw_response)

    # 1. Floor plan doorway path verification
    if task.domain == "floorplans" and any(
        k in task.variant for k in ("shortest_door_path", "red_zone_pathfinding")
    ):
        if not steps_raw:
            return "missing_steps", "Model omitted STEPS: room sequence"
        seq = _split_sequence(steps_raw)
        if len(seq) < 2:
            return "invalid_process", f"Expected >=2 rooms in path, got '{steps_raw}'"
        rooms_map = {r.lower(): r for r in sg["rooms"]}
        red_lower = {r.lower() for r in sg.get("red_zones", [])}
        door_pairs = {(a.lower(), b.lower()) for a, b in sg["doors"]} | {
            (b.lower(), a.lower()) for a, b in sg["doors"]
        }
        for r in seq:
            if r.lower() not in rooms_map:
                return "invalid_process", f"Hallucinated room '{r}' not in floor plan"
            if r.lower() in red_lower:
                return "invalid_process", f"Illegal entry into Restricted Red Zone '{r}'"
        for a, b in zip(seq, seq[1:]):
            if (a.lower(), b.lower()) not in door_pairs:
                return "invalid_process", f"Walked through solid wall between '{a}' and '{b}'"
        return "verified", f"Valid {len(seq)-1}-doorway path verified"

    # 2. Flowchart directed path verification
    if task.domain == "flowcharts" and sg.get("archetype") == "weighted_dag" and any(
        k in task.variant for k in ("shortest_latency", "constrained_shortest_latency")
    ):
        if not steps_raw:
            return "missing_steps", "Model omitted STEPS: node sequence"
        seq = _split_sequence(steps_raw)
        if len(seq) < 2:
            return "invalid_process", f"Expected >=2 nodes in path, got '{steps_raw}'"
        blocked = (sg.get("blocked_node") or "").lower()
        edges = {(e["from"].lower(), e["to"].lower()) for e in sg["edges"]}
        for n in seq:
            if blocked and n.lower() == blocked:
                return "invalid_process", f"Illegal traversal through OFFLINE node '{n}'"
        for u, v in zip(seq, seq[1:]):
            if (u.lower(), v.lower()) not in edges:
                return "invalid_process", f"Non-existent directed edge '{u} -> {v}'"
        return "verified", f"Valid {len(seq)-1}-edge directed path verified"

    # 3. UI multi-step reconciliation: did model identify the exact buggy Row ID?
    if task.domain == "ui_screens" and task.reasoning_skill == "ui_multi_step_reconciliation":
        bad_id = str(sg.get("defect_row_id") or "")
        if not bad_id:
            return "not_applicable", ""
        if not steps_raw:
            return "missing_steps", "Model omitted STEPS: buggy Row ID"
        if bad_id.lower() in steps_raw.lower():
            return "verified", f"Correctly identified defective row {bad_id}"
        return "invalid_process", f"Missed defective row {bad_id} (reported '{steps_raw}')"

    return "not_applicable", ""
