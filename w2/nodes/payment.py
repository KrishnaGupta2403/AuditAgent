"""
w2/nodes/payment.py
Calls mock payment API.
Simulates API_TIMEOUT on first attempt for demo.
Writes trace row on completion.
"""

import time
from shared.logger import log
from shared.db import write_trace


def payment_node(state: dict) -> dict:
    start = time.time()
    po    = state["input"]
    wid   = state.get("workflow_id", "WF-UNKNOWN")

    state["logs"].append(log("Payment Agent", "Processing payment..."))

    # skip if upstream error already set
    if state.get("error"):
        return state

    # simulate timeout on first attempt only
    if state.get("retry_count", 0) == 0:
        state["error"] = "API_TIMEOUT"
        state["logs"].append(log("Payment Agent", "Payment API timed out [FAIL]"))
        write_trace(
            workflow_id = wid, workflow_type = "W2",
            step_id = "payment", agent = "payment_agent",
            status = "failed",
            input_data  = {"po_no": po.get("po_no"), "amount": po.get("po_amount")},
            output_data = {"error": "API timeout", "http_status": 408},
            error_hash  = "hash_408_timeout",
            error_type  = "HTTP_408_request_timeout",
            duration_ms = int((time.time() - start) * 1000),
        )
        return state

    # retry succeeded
    txn_ref = f"TXN-{int(time.time())}"
    state["status"] = "completed"
    state["logs"].append(
        log("Payment Agent", f"Payment successful — ref {txn_ref} [OK]")
    )
    write_trace(
        workflow_id = wid, workflow_type = "W2",
        step_id = "payment", agent = "payment_agent",
        status = "success",
        input_data  = {"po_no": po.get("po_no"), "amount": po.get("po_amount")},
        output_data = {"txn_ref": txn_ref, "status": "completed"},
        duration_ms = int((time.time() - start) * 1000),
    )
    return state