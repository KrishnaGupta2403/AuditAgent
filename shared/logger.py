"""
shared/logger.py

Single log formatter used by every agent.
Replaces the individual logger.py files in W1/utils and W3.

Usage:
    from shared.logger import log

    print(log("Validation Agent", "GSTIN format checked [OK]"))
    print(log("KYC Agent", "KYC API returned 503 [FAIL]"))
    print(log("W4 Agent", "Systemic pattern detected [ALERT]"))
"""

from datetime import datetime


def log(agent: str, message: str) -> str:
    """
    Formats a single log line with timestamp and agent name.

    Output format:
        [HH:MM:SS] [Agent Name] message

    Examples
    --------
    log("Validation Agent", "All fields validated [OK]")
        → "[14:23:01] [Validation Agent] All fields validated [OK]"

    log("KYC Agent", "KYC API returned 503 [FAIL]")
        → "[14:23:02] [KYC Agent] KYC API returned 503 [FAIL]"
    """
    timestamp = datetime.now().strftime("%H:%M:%S")
    return f"[{timestamp}] [{agent}] {message}"


def log_step(
    agent:    str,
    action:   str,
    outcome:  str,
    decision: str = None,
    reason:   str = None,
) -> str:
    """
    Formats a structured step log line.
    Matches the format W3 was using in its log_trace() function.

    Output format:
        [HH:MM:SS] [Agent] action → outcome | decision | reason

    Examples
    --------
    log_step("KYC Agent", "kyc_verify", "failed", "retry", "rate 0.87 above threshold")
        → "[14:23:02] [KYC Agent] kyc_verify → failed | retry | rate 0.87 above threshold"

    log_step("W4 Agent", "pattern_check", "systemic", "alert", "3 workflows affected")
        → "[14:23:03] [W4 Agent] pattern_check → systemic | alert | 3 workflows affected"
    """
    timestamp = datetime.now().strftime("%H:%M:%S")
    base = f"[{timestamp}] [{agent}] {action} → {outcome}"

    if decision:
        base += f" | {decision}"
    if reason:
        base += f" | {reason}"

    return base


def log_section(title: str) -> str:
    """
    Prints a section separator for readable terminal output.

    Example
    -------
    log_section("W1 Client Onboarding — C-005 Gupta Pharma")
        → "══════════════════════════════════════════════════"
           "  W1 Client Onboarding — C-005 Gupta Pharma"
           "══════════════════════════════════════════════════"
    """
    width = 54
    line  = "═" * width
    return f"\n{line}\n  {title}\n{line}"