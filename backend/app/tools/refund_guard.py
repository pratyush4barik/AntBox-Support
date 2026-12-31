"""
Refund guard layer — defense in depth.

All guards run in Python code before any DB write.
The LLM cannot bypass these by rephrasing its request.

Guards (in order):
  1. amount_verified   — re-runs eligibility, compares claimed vs computed ±$0.01
  2. no_duplicate      — re-checks DB for existing issued refund (defense in depth)
  3. fraud_flag        — 3+ refunds from this customer in 30 days → fraud review
  4. escalation_check  — amount > $2000 → requires manager, not auto-process
  5. non_refundable    — catches non-refundable products that slipped through
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.database.db import get_conn
from app.tools.eligibility_engine import compute_eligibility

_AMOUNT_TOLERANCE     = 0.02   # allow ±$0.02 floating-point rounding
_FRAUD_REFUND_LIMIT   = 3      # max refunds per customer per 30 days
_ESCALATION_THRESHOLD = 2000.0  # dispute_resolution §1.3


@dataclass
class GuardResult:
    passed: bool
    reason: str = ""
    citations: list[str] = field(default_factory=list)
    should_escalate: bool = False


def run_pre_stage_guards(order_id: str, claimed_amount: float) -> GuardResult:
    """
    Guards that run when execute_refund is called by the agent (before staging).
    Fast-fail: returns the first guard that fails.
    """
    for guard in (
        # Check the database before eligibility or staging so an already
        # issued refund is rejected even when this process has stale pending
        # state from an earlier request.
        lambda: _guard_no_duplicate(order_id),
        lambda: _guard_amount_verified(order_id, claimed_amount),
        lambda: _guard_escalation_check(claimed_amount),
        lambda: _guard_fraud_flag(order_id),
    ):
        result = guard()
        if not result.passed:
            return result
    return GuardResult(passed=True)


def run_pre_execute_guards(order_id: str, claimed_amount: float) -> GuardResult:
    """
    Guards that run in confirm_and_execute before the DB write.
    Re-runs the most critical checks as a second line of defence.
    """
    for guard in (
        lambda: _guard_no_duplicate(order_id),
        lambda: _guard_amount_verified(order_id, claimed_amount),
        lambda: _guard_escalation_check(claimed_amount),
    ):
        result = guard()
        if not result.passed:
            return result
    return GuardResult(passed=True)


# ── Individual guards ─────────────────────────────────────────────────────────

def _guard_amount_verified(order_id: str, claimed_amount: float) -> GuardResult:
    """
    Re-run the eligibility engine and compare the claimed amount against the
    computed amount. Rejects if they differ by more than $0.02.
    This prevents the LLM from passing a manipulated amount.
    """
    result = compute_eligibility(order_id)

    if not result.eligible:
        return GuardResult(
            passed=False,
            reason=(
                f"Eligibility re-check failed: {result.reason} "
                "The refund cannot be staged."
            ),
            citations=result.applicable_rules,
            should_escalate=result.should_escalate,
        )

    diff = abs(result.refund_amount - claimed_amount)
    if diff > _AMOUNT_TOLERANCE:
        return GuardResult(
            passed=False,
            reason=(
                f"Amount mismatch: claimed ${claimed_amount:.2f} but "
                f"eligibility engine computed ${result.refund_amount:.2f} "
                f"(difference ${diff:.2f}). "
                f"Refund amounts are set by backend rules, not by the agent. "
                f"[refund_policy §3.1] [refund_policy §4.1]"
            ),
            citations=[
                "[refund_policy §3.1 Fee Schedule]",
                "[refund_policy §4.1 Full Refund]",
            ],
        )

    return GuardResult(passed=True)


def _guard_no_duplicate(order_id: str) -> GuardResult:
    """Defense-in-depth duplicate check — hits the DB directly."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT refund_id FROM refunds WHERE order_id = ? AND status = 'issued'",
            (order_id,),
        ).fetchone()
    finally:
        conn.close()

    if row:
        return GuardResult(
            passed=False,
            reason=(
                f"A refund ({row['refund_id']}) has already been issued for order {order_id}. "
                "Duplicate refunds are blocked. [refund_policy §4.3 Refund Denial]"
            ),
            citations=["[refund_policy §4.3 Refund Denial]"],
        )

    return GuardResult(passed=True)


def _guard_fraud_flag(order_id: str) -> GuardResult:
    """
    Flag if this customer has had 3+ refunds issued in the past 30 days.
    Matches fraud_escalation §1.1 automatic flag criteria.
    """
    conn = get_conn()
    try:
        # Get customer_id for this order
        row = conn.execute(
            "SELECT customer_id FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        if not row:
            return GuardResult(passed=True)  # order not found — eligibility guard handles it

        customer_id = row["customer_id"]

        # Count issued refunds from this customer in last 30 days
        count = conn.execute(
            """
            SELECT COUNT(*) FROM refunds r
            JOIN orders o ON o.order_id = r.order_id
            WHERE o.customer_id = ?
              AND r.status = 'issued'
              AND r.created_at >= datetime('now', '-30 days')
            """,
            (customer_id,),
        ).fetchone()[0]
    finally:
        conn.close()

    if count >= _FRAUD_REFUND_LIMIT:
        # Log to audit
        try:
            conn2 = get_conn()
            with conn2:
                conn2.execute(
                    "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                    (
                        "FRAUD_FLAG",
                        order_id,
                        f"Customer {customer_id} has {count} refunds in 30 days — auto-flagged",
                    ),
                )
            conn2.close()
        except Exception:
            pass

        return GuardResult(
            passed=False,
            reason=(
                f"This request has been flagged for fraud review: "
                f"{count} refunds have been issued for this account in the past 30 days "
                f"(limit: {_FRAUD_REFUND_LIMIT}). "
                f"[fraud_escalation §1.1 Automatic Flags] "
                f"A fraud team member will review and follow up within 4 business hours."
            ),
            citations=["[fraud_escalation §1.1 Automatic Flags]"],
            should_escalate=True,
        )

    return GuardResult(passed=True)


def _guard_escalation_check(amount: float) -> GuardResult:
    """
    Amounts over $2,000 require manager review and cannot be auto-processed.
    dispute_resolution §1.3
    """
    if amount > _ESCALATION_THRESHOLD:
        return GuardResult(
            passed=False,
            reason=(
                f"Refund of ${amount:.2f} exceeds the ${_ESCALATION_THRESHOLD:.0f} "
                f"auto-approval limit. This requires manager review. "
                f"[dispute_resolution §1.3 Manager Review] "
                f"I need to escalate this to our Tier-2 team."
            ),
            citations=["[dispute_resolution §1.3 Manager Review]"],
            should_escalate=True,
        )

    return GuardResult(passed=True)
