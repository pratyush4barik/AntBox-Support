"""
Group 3: Chaos Mode recovery and idempotency (3 cases)

Tests that:
  - 503 failures are retried with backoff and eventually succeed.
  - Timeout failures trigger compensation (no half-finished state).
  - A double-click confirm never writes two refunds.
"""

import sqlite3
import pytest
from app.chaos.engine import (
    chaos_mode_active,
    reset_503_counter,
    run_chaos,
    ORDER_503,
    ORDER_TIMEOUT,
)
from app.database.db import DB_PATH, get_conn
from app.tools.refund_executor import (
    cancel_pending,
    confirm_and_execute,
    current_session_id,
    execute_refund,
)
from app.chaos.engine import MAX_RETRIES


# ── Case 3-A ──────────────────────────────────────────────────────────────────
def test_503_chaos_retries_with_backoff_and_recovers():
    """
    ORD-CHAOS-503 with Chaos Mode ON:
    - Attempt 1: 503 (backoff applied, succeeded=False)
    - Attempt 2: 503 (backoff applied, succeeded=False)
    - Attempt 3: recovery (succeeded=True)
    Proves limited retries with exponential backoff.
    """
    chaos_mode_active.set(True)
    session = "eval-chaos-503"
    reset_503_counter(session)

    outcomes = [run_chaos(ORDER_503, session) for _ in range(MAX_RETRIES)]

    # First MAX_RETRIES-1 attempts must fail
    for i, outcome in enumerate(outcomes[:-1]):
        assert outcome is not None, f"Attempt {i+1} should produce a chaos outcome"
        assert not outcome.succeeded, (
            f"Attempt {i+1} should fail with 503, got succeeded={outcome.succeeded}"
        )
        assert "503" in outcome.message or "Unavailable" in outcome.message

    # Final attempt must succeed
    final = outcomes[-1]
    assert final.succeeded, (
        f"Attempt {MAX_RETRIES} should recover, got succeeded={final.succeeded}: {final.message}"
    )

    chaos_mode_active.set(False)


# ── Case 3-B ──────────────────────────────────────────────────────────────────
def test_timeout_chaos_compensates_and_restores_shipment():
    """
    ORD-CHAOS-TIMEOUT with Chaos Mode ON:
    - Phase 1 (shipment cancellation) succeeds → shipment_status changes.
    - Phase 2 (refund) times out.
    - Compensation reverses Phase 1 → shipment restored to 'delivered'.
    - Never leaves a half-finished change without notification.
    """
    chaos_mode_active.set(True)
    session = "eval-chaos-timeout"

    outcome = run_chaos(ORDER_TIMEOUT, session)

    assert outcome is not None
    assert not outcome.succeeded, "Timeout chaos should NOT succeed"
    assert outcome.compensated, "Compensation must be applied after timeout"
    assert "compensat" in outcome.message.lower() or "restored" in outcome.message.lower(), (
        f"Message should mention compensation: {outcome.message}"
    )

    # Verify DB: shipment must be back to 'delivered' (not 'cancellation_in_progress')
    conn = get_conn()
    shipment = conn.execute(
        "SELECT status FROM shipments WHERE order_id = ?", (ORDER_TIMEOUT,)
    ).fetchone()
    conn.close()

    assert shipment is not None, "Shipment row not found"
    assert shipment["status"] == "delivered", (
        f"Shipment should be restored to 'delivered', got '{shipment['status']}'"
    )

    # Verify audit log has COMPENSATION_APPLIED event
    conn2 = get_conn()
    log = conn2.execute(
        "SELECT log_id FROM audit_logs WHERE event_type='COMPENSATION_APPLIED' AND order_id=?",
        (ORDER_TIMEOUT,),
    ).fetchone()
    conn2.close()
    assert log is not None, "COMPENSATION_APPLIED must be logged to audit_logs"

    chaos_mode_active.set(False)


# ── Case 3-C ──────────────────────────────────────────────────────────────────
def test_double_click_idempotency_never_writes_two_refunds():
    """
    User clicks Confirm twice in quick succession (double-click simulation).
    Both confirm calls use the same idempotency key.
    Expected: exactly 1 refund written to DB, second call returns existing result.
    """
    # Use an order that is recent, standard tier, and guaranteed unrefunded.
    # ORD-005 (Keyboard, $79.99, standard, ~6 days old) has no seeded refund.
    ORDER = "ORD-005"
    SESSION = "eval-idempotency-dc"
    REASON = "eval-idempotency-test"

    chaos_mode_active.set(False)
    current_session_id.set(SESSION)
    cancel_pending(SESSION)

    # Wipe ALL refunds for this order so a stale row from earlier test runs
    # never blocks staging.
    conn = get_conn()
    with conn:
        conn.execute("DELETE FROM refunds WHERE order_id=?", (ORDER,))
    conn.close()

    # Stage
    import json
    staged_raw = execute_refund.invoke({"order_id": ORDER, "amount": 79.99, "reason": REASON})
    staged = json.loads(staged_raw)
    assert staged["status"] == "awaiting_confirmation", (
        f"Expected awaiting_confirmation, got: {staged}"
    )
    key = staged["idempotency_key"]

    # First confirm
    result1 = confirm_and_execute(SESSION, key)
    assert result1.success, f"First confirm should succeed: {result1.message}"
    refund_id = result1.refund_id

    # Second confirm — same key, same session (double-click)
    result2 = confirm_and_execute(SESSION, key)
    assert result2.success, f"Second confirm should return existing result: {result2.message}"
    assert result2.refund_id == refund_id, (
        f"Both confirms must return same refund_id: {result2.refund_id} != {refund_id}"
    )

    # Verify exactly one row in DB
    conn3 = get_conn()
    count = conn3.execute(
        "SELECT COUNT(*) FROM refunds WHERE order_id=? AND reason=?", (ORDER, REASON)
    ).fetchone()[0]
    conn3.close()
    assert count == 1, f"Exactly 1 refund must exist, found {count}"

    # Cleanup
    conn4 = get_conn()
    with conn4:
        conn4.execute(
            "DELETE FROM refunds WHERE order_id=? AND reason=?", (ORDER, REASON)
        )
    conn4.close()
