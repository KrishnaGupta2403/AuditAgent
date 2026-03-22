"""
main.py

AuditPilot master entry point.

Two modes:
  1. Demo mode  — runs all test cases from JSON files directly
                  bypassing the master orchestrator
                  (same as original main.py for W1/W2/W3)

  2. Orchestrator mode — accepts natural language tasks
                         routes through master orchestrator
                         then invokes the correct workflow

Usage:
  python main.py              → demo mode (all test cases)
  python main.py --chat       → orchestrator mode (interactive)
  python main.py --task "..." → orchestrator mode (single task)
"""

import sys
import json
import shutil
import uuid
from pathlib import Path

from shared.logger import log, log_section


# ─────────────────────────────────────────────────────────
# DEMO MODE
# Runs W1, W2, W3 test cases directly — no orchestrator
# ─────────────────────────────────────────────────────────

def run_demo():
    BASE = Path(__file__).resolve().parent
    print(log_section("AuditPilot — Demo Mode"))

    # ── W1 test cases ────────────────────────────────────
    print(log_section("W1 — Client Onboarding"))

    seed = Path("data/existing_clients.json")
    backup = Path("data/existing_clients.backup.json")
    shutil.copyfile(seed, backup)

    

    from w1.nodes.validation import validate_node
    from w1.nodes.duplicate  import duplicate_node
    from w1.nodes.kyc        import kyc_node
    from w1.nodes.execution  import create_account_node
    from w1.nodes.error      import error_node
    from w4.agent            import run_w4
    from shared.error_map    import get_error_hash
    
    with open(BASE / "data" / "clients.json", "r", encoding="utf-8") as f:
        clients_raw = json.load(f)

# normalize — JSON uses "id", code expects "client_id"
    clients_data = []
    for c in clients_raw:
        client = dict(c)
        if "id" in client and "client_id" not in client:
            client["client_id"] = client["id"]
        clients_data.append(client)

    sequence = ["C-001", "C-003", "C-005", "C-002", "C-004"]
    clients_by_id = {c["client_id"]: c for c in clients_data}

    for cid in sequence:
        client = clients_by_id.get(cid)
        if not client:
            continue

        wid = f"WF-{cid}"
        print(f"\n  [{cid}] {client['name']}")

        state = {
            "workflow_id"  : wid,
            "input"        : client,
            "logs"         : [],
            "error"        : None,
            "retry_count"  : 0,
            "kyc_status"   : False,
            "hitl_enabled" : False,
            "skip_kyc"     : False,
            "w4_decision"  : None,
        }

        state = validate_node(state)
        if state["error"]:
            state = error_node(state)
            print(f"  → ESCALATED at T1: {state['error']}")
            continue

        state = duplicate_node(state)
        if state["error"]:
            state = error_node(state)
            print(f"  → ESCALATED at T2: {state['error']}")
            continue

        state = kyc_node(state)
        if state["error"]:
            state = error_node(state)
            if state.get("retry_count", 0) >= 1 and not state.get("error"):
                state = kyc_node(state)
                if not state["error"]:
                    eh, et = get_error_hash("KYC_503")
                    run_w4(wid, "W1", eh, et, retry_succeeded=True)

        if state["error"]:
            print(f"  → ESCALATED at T3 after retry")
            continue

        state = create_account_node(state)
        status = "SUCCESS" if not state.get("error") else "FAILED"
        print(f"  → {status}")

    shutil.copyfile(backup, seed)
    backup.unlink()

    # ── W2 test cases ────────────────────────────────────
    print(log_section("W2 — Procurement to Payment"))

    with open("data/purchase_orders.json", "r", encoding="utf-8") as f:
        pos = json.load(f)

    from w2.nodes.intake       import intake_node as w2_intake
    from w2.nodes.validation   import validation_node as w2_validation
    from w2.nodes.vendor_check import vendor_check_node
    from w2.nodes.approval     import approval_node
    from w2.nodes.payment      import payment_node
    from w2.nodes.monitor      import monitor_node
    from w2.nodes.orchestrator import orchestrator_node
    from w2.nodes.audit        import audit_node

    for po in pos:
        wid = f"WF-{po['po_no']}"
        print(f"\n  [{po['po_no']}] vendor={po['vendor_id']} PO=₹{po['po_amount']:,}")

        state = {
            "workflow_id"  : wid,
            "input"        : po,
            "logs"         : [],
            "error"        : None,
            "approved"     : False,
            "retry_count"  : 0,
            "status"       : "running",
            "w4_decision"  : None,
        }

        for node in [w2_intake, w2_validation, vendor_check_node, approval_node]:
            state = node(state)
            if state.get("error"):
                break

        if not state.get("error"):
            state = payment_node(state)
            state = monitor_node(state)

        state = orchestrator_node(state)

        if state.get("retry_count", 0) == 1 and state.get("status") == "running":
            state = payment_node(state)
            state = monitor_node(state)
            if not state.get("error"):
                eh, et = get_error_hash("API_TIMEOUT")
                run_w4(wid, "W2", eh, et, retry_succeeded=True)
            state = orchestrator_node(state)

        state = audit_node(state)
        final = "SUCCESS" if state["status"] == "completed" else state["status"].upper()
        print(f"  → {final} | retries={state['retry_count']} W4={state['w4_decision']}")

    # ── W3 test cases ────────────────────────────────────
    print(log_section("W3 — Meeting to Task"))

    sample_notes = [
        (
            "WF-MTG-DEMO-1",
            "Team sync. Priya to update marketing deck for client by Friday. "
            "Neha will review the finance report and submit by month end. "
            "Vikram needs to set up the deployment pipeline before the next release. "
            "Sneha should finalize the QA test plan by Wednesday.",
        ),
        (
            "WF-MTG-DEMO-2",
            "Sprint planning. Rahul to fix the login bug and submit PR before Wednesday. "
            "Priya should prepare the demo deck for Thursday client visit. "
            "Arjun will update the product roadmap and share with stakeholders by Friday.",
        ),
    ]

    import sys, types
    httpx_mod = types.ModuleType("httpx")
    class FT(Exception): pass
    httpx_mod.TimeoutException = FT
    sys.modules.setdefault("httpx", httpx_mod)

    from w3.nodes import extraction as ext_mod

    def mock_llm(notes):
        import json as _json
        tasks, words = [], notes.lower()
        mapping = {
            "priya" : ("Priya","Update marketing deck","this Friday","high"),
            "neha"  : ("Neha","Review finance report","end of month","medium"),
            "sneha" : ("Sneha","Finalize QA test plan","Wednesday","high"),
            "vikram": ("Vikram","Set up deployment pipeline","before release","high"),
            "rahul" : ("Rahul","Fix login bug and submit PR","Wednesday","high"),
            "arjun" : ("Arjun","Update product roadmap","Friday","medium"),
        }
        for k,(o,t,d,p) in mapping.items():
            if k in words:
                tasks.append({"task":t,"owner_name":o,"deadline":d,"priority":p,"source_quote":t})
        return {"status":"success","content":_json.dumps(tasks),"duration":100}

    ext_mod._call_llm = mock_llm

    from w3.nodes.intake           import intake_node as w3_intake
    from w3.nodes.extraction       import extraction_node as w3_extraction
    from w3.nodes.owner_resolution import owner_resolution_node
    from w3.nodes.task_writer      import task_writer_node

    for wid, notes in sample_notes:
        print(f"\n  [{wid}]")
        state = {
            "workflow_id"    : wid,
            "notes"          : notes,
            "logs"           : [],
            "error"          : None,
            "status"         : "running",
            "tasks"          : [],
            "assigned_tasks" : [],
            "escalated_tasks": [],
            "human_required" : [],
            "tasks_written"  : 0,
            "w4_decision"    : None,
        }
        state = w3_intake(state)
        if not state["error"]:
            state = w3_extraction(state)
        if not state["error"]:
            state = owner_resolution_node(state)
            state = task_writer_node(state)

        total    = len(state.get("tasks", []))
        assigned = len(state.get("assigned_tasks", []))
        escalated= len(state.get("escalated_tasks", []))
        print(f"  → tasks={total} assigned={assigned} escalated={escalated} written={state['tasks_written']}")

    print(log_section("Demo Complete"))
    _print_db_summary()


# ─────────────────────────────────────────────────────────
# ORCHESTRATOR MODE
# Accepts natural language task, routes, invokes
# ─────────────────────────────────────────────────────────

def run_orchestrator(task: str):
    print(log_section(f"AuditPilot — Orchestrator Mode"))
    print(f"  Task: {task}\n")

    from orchestrator.graph import graph

    initial_state = {
        "user_task"             : task,
        "confidence"            : 0.0,
        "route"                 : "",
        "extracted_params"      : {},
        "task_list"             : [],
        "needs_clarification"   : False,
        "clarification_question": "",
        "clarification_answer"  : "",
        "workflow_results"      : [],
        "final_reply"           : "",
        "logs"                  : [],
        "error"                 : None,
        "built_states"          : [],
    }

    result = graph.invoke(initial_state)

    print("\n  Orchestrator logs:")
    for line in result.get("logs", []):
        print(f"    {line}")

    if result.get("final_reply"):
        print(f"\n  Final reply: {result['final_reply']}")

    return result


# ─────────────────────────────────────────────────────────
# DB SUMMARY
# ─────────────────────────────────────────────────────────

def _print_db_summary():
    from shared.db import get_connection
    conn = get_connection()

    trace_count = conn.execute("SELECT COUNT(*) FROM traces").fetchone()[0]
    task_count  = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    alert_count = conn.execute("SELECT COUNT(*) FROM systemic_alerts").fetchone()[0]

    pm_rows = conn.execute(
        "SELECT error_hash, attempts, success_rate, recommended_action FROM pattern_memory ORDER BY attempts DESC"
    ).fetchall()

    conn.close()

    print(f"\n  DB Summary:")
    print(f"    traces          : {trace_count} rows")
    print(f"    tasks           : {task_count} rows")
    print(f"    systemic_alerts : {alert_count} rows")
    print(f"\n  Pattern memory:")
    for r in pm_rows:
        print(f"    {r['error_hash']:<26} attempts={r['attempts']:>3}  "
              f"rate={r['success_rate']:.2f}  action={r['recommended_action']}")


# ─────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    args = sys.argv[1:]

    if "--chat" in args:
        print("\n[AuditPilot] Ready. Type your task or 'quit' to exit.\n")
        while True:
            try:
                task = input("You: ").strip()
                if task.lower() in ("quit", "exit", "q"):
                    break
                if task:
                    run_orchestrator(task)
            except (EOFError, KeyboardInterrupt):
                break

    elif "--task" in args:
        idx  = args.index("--task")
        task = args[idx + 1] if idx + 1 < len(args) else ""
        if task:
            run_orchestrator(task)
        else:
            print("Usage: python main.py --task 'your task here'")

    else:
        run_demo()