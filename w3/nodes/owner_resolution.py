"""
w3/nodes/owner_resolution.py  —  T10

Resolves owner names from tasks to actual team members.
Calls W4 when owner is ambiguous (two Rahuls) or not found.

Replaces the standalone resolve_owner() function in original W3.
No local pattern memory — W4 owns all pattern decisions.
Writes trace rows to SQLite for every resolution outcome.
"""

import json
import time
from pathlib import Path

from shared.logger import log
from shared.db import write_trace
from shared.error_map import get_error_hash
from w4.agent import run_w4

DATA_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "team_members.json"


def _load_team() -> list:
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def _resolve_one(owner_name: str, team: list) -> dict:
    """
    Fuzzy matches owner_name against team members.
    Returns resolution dict with status:
        "resolved"  — exactly one match
        "ambiguous" — two or more matches
        "not_found" — zero matches
    """
    name_lower = owner_name.lower().strip()
    matches = [
        m for m in team
        if name_lower in m.get("full_name", "").lower()
    ]

    if len(matches) == 1:
        return {
            "status": "resolved",
            "member": matches[0],
        }
    elif len(matches) > 1:
        return {
            "status" : "ambiguous",
            "matches": matches,
            "reason" : f"Found {len(matches)} people named '{owner_name}'",
        }
    else:
        return {
            "status": "not_found",
            "reason": f"No team member named '{owner_name}'",
        }


def owner_resolution_node(state: dict) -> dict:
    start = time.time()
    wid   = state.get("workflow_id", "WF-UNKNOWN")
    tasks = state.get("tasks", [])

    state["logs"].append(
        log("Owner Resolution Agent", f"Resolving owners for {len(tasks)} tasks...")
    )

    team             = _load_team()
    assigned_tasks   = []
    escalated_tasks  = []
    human_required   = []

    for task in tasks:
        owner_name = task.get("owner_name", "")
        resolution = _resolve_one(owner_name, team)
        t_start    = time.time()

        # ── clean resolution ─────────────────────────────
        if resolution["status"] == "resolved":
            member = resolution["member"]
            assigned_tasks.append({
                "task"           : task["task"],
                "owner"          : member,
                "deadline"       : task.get("deadline"),
                "priority"       : task.get("priority"),
                "source_quote"   : task.get("source_quote"),
                "decision"       : "assigned",
                "decision_reason": f"Exact match found for '{owner_name}'",
            })
            state["logs"].append(
                log("Owner Resolution Agent",
                    f"'{owner_name}' → {member['full_name']} ({member['role']}) [OK]")
            )
            write_trace(
                workflow_id = wid, workflow_type = "W3",
                step_id = "T10_owner_resolution", agent = "owner_resolution_agent",
                status = "success",
                input_data  = {"owner_name": owner_name},
                output_data = {"member_id": member["id"], "member_name": member["full_name"]},
                duration_ms = int((time.time() - t_start) * 1000),
            )

        # ── ambiguous — call W4 ──────────────────────────
        elif resolution["status"] == "ambiguous":
            error_hash, error_type = get_error_hash("ambiguous")
            options_str = ", ".join(
                m["full_name"] for m in resolution["matches"]
            )

            state["logs"].append(
                log("Owner Resolution Agent",
                    f"'{owner_name}' is ambiguous — {options_str} — calling W4 [WARN]")
            )

            w4_result = run_w4(
                workflow_id    = wid,
                workflow_type  = "W3",
                error_hash     = error_hash,
                error_type     = error_type,
                retry_succeeded= False,
            )

            escalated_tasks.append({
                "task"           : task["task"],
                "owner_searched" : owner_name,
                "deadline"       : task.get("deadline"),
                "priority"       : task.get("priority"),
                "source_quote"   : task.get("source_quote"),
                "decision"       : "escalated",
                "decision_reason": resolution["reason"],
                "options"        : resolution["matches"],
                "human_action"   : f"Choose between: {options_str}",
                "w4_decision"    : w4_result["decision"]["decision"],
            })
            human_required.append({
                "step"         : "owner_resolution",
                "task"         : task["task"],
                "reason"       : resolution["reason"],
                "action_needed": f"Choose between: {options_str}",
            })

            write_trace(
                workflow_id = wid, workflow_type = "W3",
                step_id = "T10_owner_resolution", agent = "owner_resolution_agent",
                status = "escalated",
                input_data  = {"owner_name": owner_name},
                output_data = {
                    "status" : "ambiguous",
                    "options": [m["full_name"] for m in resolution["matches"]],
                },
                error_hash  = error_hash,
                error_type  = error_type,
                decision    = "escalate",
                decision_reason = resolution["reason"],
                duration_ms = int((time.time() - t_start) * 1000),
            )

        # ── not found — call W4 ──────────────────────────
        else:
            error_hash, error_type = get_error_hash("not_found")

            state["logs"].append(
                log("Owner Resolution Agent",
                    f"'{owner_name}' not found in team — calling W4 [FAIL]")
            )

            w4_result = run_w4(
                workflow_id    = wid,
                workflow_type  = "W3",
                error_hash     = error_hash,
                error_type     = error_type,
                retry_succeeded= False,
            )

            escalated_tasks.append({
                "task"           : task["task"],
                "owner_searched" : owner_name,
                "deadline"       : task.get("deadline"),
                "priority"       : task.get("priority"),
                "source_quote"   : task.get("source_quote"),
                "decision"       : "escalated",
                "decision_reason": resolution["reason"],
                "human_action"   : f"Add '{owner_name}' to team or correct the name",
                "w4_decision"    : w4_result["decision"]["decision"],
            })
            human_required.append({
                "step"         : "owner_resolution",
                "task"         : task["task"],
                "reason"       : resolution["reason"],
                "action_needed": f"Add '{owner_name}' to team or correct the name",
            })

            write_trace(
                workflow_id = wid, workflow_type = "W3",
                step_id = "T10_owner_resolution", agent = "owner_resolution_agent",
                status = "failed",
                input_data  = {"owner_name": owner_name},
                output_data = {"status": "not_found"},
                error_hash  = error_hash,
                error_type  = error_type,
                decision    = "escalate",
                decision_reason = resolution["reason"],
                duration_ms = int((time.time() - t_start) * 1000),
            )

    # ── store results in state ───────────────────────────
    state["assigned_tasks"]  = assigned_tasks
    state["escalated_tasks"] = escalated_tasks
    state["human_required"]  = human_required

    total    = len(tasks)
    assigned = len(assigned_tasks)
    state["logs"].append(
        log("Owner Resolution Agent",
            f"Done — assigned={assigned} escalated={len(escalated_tasks)} "
            f"of {total} tasks [OK]")
    )

    return state