"""
w2/nodes/audit.py
Final audit log — records outcome and metrics.
Writes trace row on completion.
"""

import time
from shared.logger import log
from shared.db import write_trace


def audit_node(state: dict) -> dict:
    start  = time.time()
    wid    = state.get("workflow_id", "WF-UNKNOWN")
    status = state.get("status", "unknown")

    state["logs"].append(log("Audit Agent", "Writing audit record..."))
    state["logs"].append(
        log("Audit Agent",
            f"Status: {status} | Retries: {state.get('retry_count', 0)} "
            f"| W4 decision: {state.get('w4_decision', 'none')} [OK]")
    )

    write_trace(
        workflow_id = wid, workflow_type = "W2",
        step_id = "audit", agent = "audit_agent",
        status = "success",
        input_data  = {"status": status},
        output_data = {
            "final_status" : status,
            "retry_count"  : state.get("retry_count", 0),
            "w4_decision"  : state.get("w4_decision"),
            "approved"     : state.get("approved", False),
        },
        duration_ms = int((time.time() - start) * 1000),
    )
    return state