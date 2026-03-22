"""
w2/nodes/orchestrator.py  —  W4 integration point for W2

Replaces all hardcoded retry/escalate logic with W4 calls.
Old behaviour: if error == X → do Y  (hardcoded)
New behaviour: call run_w4() → read decision → act on it
"""

import time
from shared.logger import log
from shared.db import write_trace
from shared.error_map import get_error_hash, is_retryable
from w4.agent import run_w4


def orchestrator_node(state: dict) -> dict:
    start = time.time()
    wid   = state.get("workflow_id", "WF-UNKNOWN")
    error = state.get("error")

    # no error — payment succeeded cleanly
    if not error:
        state["logs"].append(log("Orchestrator", "No error — workflow completed [OK]"))
        return state

    state["logs"].append(log("Orchestrator", f"Error received: {error}"))

    # ── translate to W4 hash ─────────────────────────────
    error_hash, error_type = get_error_hash(error)

    # ── write orchestrator trace row ─────────────────────
    write_trace(
        workflow_id = wid, workflow_type = "W2",
        step_id = "orchestrator", agent = "orchestrator_agent",
        status = "escalated",
        input_data  = {"error": error, "retry_count": state.get("retry_count", 0)},
        output_data = {"calling_w4": True, "error_hash": error_hash},
        error_hash  = error_hash,
        error_type  = error_type,
        duration_ms = int((time.time() - start) * 1000),
    )

    # ── fast path: never-retry errors ────────────────────
    if not is_retryable(error_hash):
        state["logs"].append(
            log("Orchestrator", f"Non-retryable — escalating immediately [FAIL]")
        )
        state["status"]      = "failed"
        state["w4_decision"] = "escalate"
        state["error"]       = None
        return state

    # ── call W4 ──────────────────────────────────────────
    state["logs"].append(
        log("Orchestrator", f"Calling W4 for decision on {error_hash}...")
    )

    w4_result  = run_w4(
        workflow_id    = wid,
        workflow_type  = "W2",
        error_hash     = error_hash,
        error_type     = error_type,
        retry_succeeded= False,
    )

    decision    = w4_result["decision"]["decision"]
    rate        = w4_result["decision"].get("success_rate")
    is_systemic = w4_result["pattern"]["is_systemic"]

    state["w4_decision"] = decision

    state["logs"].append(log(
        "Explainability Agent",
        f"W4 decision: {decision.upper()} "
        f"(rate={rate}, systemic={is_systemic})"
    ))

    if is_systemic:
        state["logs"].append(log(
            "Escalation Agent",
            f"SYSTEMIC PATTERN — same error across "
            f"{w4_result['pattern']['count']} workflows [ALERT]"
        ))

    # ── act on decision ───────────────────────────────────
    if decision == "retry" and state.get("retry_count", 0) < 1:
        state["retry_count"] = state.get("retry_count", 0) + 1
        state["error"]       = None
        state["logs"].append(
            log("Orchestrator",
                f"Retrying based on W4 decision (rate={rate}) [RETRY]")
        )

    elif decision == "retry" and state.get("retry_count", 0) >= 1:
        state["logs"].append(
            log("Orchestrator", "Max retries reached — escalating [FAIL]")
        )
        state["status"]      = "failed"
        state["w4_decision"] = "escalate"
        state["error"]       = None

    else:
        state["logs"].append(
            log("Orchestrator",
                f"Escalating — W4 reason: {w4_result['decision']['reason']} [FAIL]")
        )
        state["status"] = "failed"
        state["error"]  = None

    return state