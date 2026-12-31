"""
Tool 3: execute_refund — the refund executor.

Stage 1 (called by agent via LangChain tool):
  - Runs pre-stage guards (amount verification, fraud flag, $2k escalation).
  - Generates idempotency key and stores a PendingRefund.
  - Returns awaiting_confirmation — no DB write yet.

Stage 2 (called by /confirm endpoint, NOT by LLM):
  - Re-runs pre-execute guards (duplicate check + amount verification).
  - Writes refund to DB only if all guards pass.
  - Idempotent: same key submitted twice → returns existing result, no duplicate.
"""

import json
import uuid
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.chaos.engine import ChaosType, chaos_mode_active, run_chaos
from app.database.db import get_conn
from app.tools.refund_guard import run_pre_execute_guards, run_pre_stage_guards

# ── Context var — set by graph.py before each agent invocation ────────────────
current_session_id: ContextVar[str] = ContextVar("current_session_id", default="__none__")

# ── Pending refund store: session_id → PendingRefund ─────────────────────────
_pending: dict[str, "PendingRefund"] = {}


@dataclass
class PendingRefund:
    session_id: str
    order_id: str
    amount: float
    reason: str
    idempotency_key: str


# ── Tool input schema ─────────────────────────────────────────────────────────

class ExecuteRefundInput(BaseModel):
    order_id: str = Field(description="The order ID to refund")
    amount: float = Field(
        description="Refund amount in USD — must be the exact value returned by check_eligibility"
    )
    reason: str = Field(description="Short reason for the refund (1–2 sentences)")


@tool(args_schema=ExecuteRefundInput)
def execute_refund(order_id: str, amount: float, reason: str) -> str:
    """
    Stage a refund for human approval. Runs safety guards first — if any fail
    the refund is blocked and the reason is returned. If all pass, generates an
    idempotency key and waits for the user to click Confirm.
    Does NOT write to the database.
    """
    session_id = current_session_id.get()

    # ── Pre-stage guards ──────────────────────────────────────────────────────
    guard = run_pre_stage_guards(order_id=order_id, claimed_amount=amount)
    if not guard.passed:
        # A worker may retain a staged request after another worker completed
        # the refund. Do not let that stale state make a completed refund look
        # confirmable again.
        existing = _pending.get(session_id)
        if existing and existing.order_id == order_id:
            _pending.pop(session_id, None)
        _log_guard_block(order_id, guard.reason)
        return json.dumps({
            "status": "blocked",
            "reason": guard.reason,
            "citations": guard.citations,
            "should_escalate": guard.should_escalate,
        })

    # Idempotency: a still-valid staged request for this session and order
    # keeps its existing confirmation key. The DB guards above always run
    # first, so completed refunds cannot be presented as pending.
    existing = _pending.get(session_id)
    if existing and existing.order_id == order_id:
        return json.dumps({
            "status": "awaiting_confirmation",
            "idempotency_key": existing.idempotency_key,
            "order_id": order_id,
            "amount": existing.amount,
            "label": f"Refund ${existing.amount:.2f} for order {order_id}",
            "detail": existing.reason,
        })

    # ── Stage the refund ──────────────────────────────────────────────────────
    idem_key = f"refund-{order_id}-{uuid.uuid4().hex[:10]}"
    _pending[session_id] = PendingRefund(
        session_id=session_id,
        order_id=order_id,
        amount=round(amount, 2),
        reason=reason,
        idempotency_key=idem_key,
    )

    return json.dumps({
        "status": "awaiting_confirmation",
        "idempotency_key": idem_key,
        "order_id": order_id,
        "amount": round(amount, 2),
        "label": f"Refund ${amount:.2f} for order {order_id}",
        "detail": reason,
    })


# ── Stage 2: executed by /confirm, never by the LLM ──────────────────────────

class RefundExecutionResult(BaseModel):
    success: bool
    message: str
    refund_id: str = ""
    citations: list[str] = []


def confirm_and_execute(session_id: str, idempotency_key: str) -> RefundExecutionResult:
    """
    Execute the staged refund after user confirmation.
    Defense-in-depth: re-runs guards before writing to DB.
    Idempotent: a double-click with the same key returns the existing result.
    """
    conn = get_conn()
    try:
        # ── 1. DB-first idempotency check (double-click / retry guard) ────────
        # Check DB BEFORE checking _pending so a retry after success always
        # returns the existing result instead of "no pending refund".
        existing_row = conn.execute(
            "SELECT refund_id, status FROM refunds WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()
    finally:
        conn.close()

    if existing_row:
        _pending.pop(session_id, None)
        return RefundExecutionResult(
            success=True,
            refund_id=existing_row["refund_id"],
            message=(
                f"Refund already processed (ID: {existing_row['refund_id']}, "
                f"status: {existing_row['status']}). "
                "No duplicate issued — idempotency key already consumed. "
                "[refund_policy §4.3 Refund Denial]"
            ),
            citations=["[refund_policy §4.3 Refund Denial]"],
        )

    # ── 2. Check pending state ────────────────────────────────────────────────
    pending = _pending.get(session_id)

    if not pending:
        return RefundExecutionResult(
            success=False,
            message=(
                "No pending refund found for this session. "
                "It may have already been processed or the session expired."
            ),
        )

    if pending.idempotency_key != idempotency_key:
        return RefundExecutionResult(
            success=False,
            message="Idempotency key mismatch — please restart the refund flow.",
        )

    # ── Pre-execute guards (second line of defence) ───────────────────────────
    guard = run_pre_execute_guards(
        order_id=pending.order_id,
        claimed_amount=pending.amount,
    )
    if not guard.passed:
        del _pending[session_id]
        _log_guard_block(pending.order_id, guard.reason)
        return RefundExecutionResult(
            success=False,
            message=f"Refund blocked at execution stage: {guard.reason}",
            citations=guard.citations,
        )

    # ── Chaos Mode retry loop ─────────────────────────────────────────────────
    # Runs only when chaos_mode_active is True (set by the request context).
    # Attempts 1–(MAX_RETRIES-1): 503 → backoff → retry.
    # Attempt MAX_RETRIES: either succeeds (503 scenario) or fails with
    # compensation (timeout scenario).
    from app.chaos.engine import MAX_RETRIES as _MAX_RETRIES
    chaos_messages: list[str] = []

    for attempt in range(_MAX_RETRIES):
        chaos = run_chaos(pending.order_id, session_id)

        if chaos is None:
            break  # no chaos — proceed to DB write

        chaos_messages.append(chaos.message)

        if chaos.chaos_type == ChaosType.TIMEOUT:
            # Partial change was already reversed by the engine (compensation).
            del _pending[session_id]
            return RefundExecutionResult(
                success=False,
                message=chaos.message,
                citations=["[fraud_escalation §2.1 Agent Responsibilities]"],
            )

        if chaos.chaos_type == ChaosType.SERVICE_UNAVAILABLE:
            if chaos.succeeded:
                # 503 cleared — break out of loop and write to DB
                chaos_messages.append(
                    f"[Chaos Mode] Recovered after {attempt + 1} retries. Proceeding."
                )
                break
            # Still failing — loop will retry (or exhaust attempts)
            if attempt == _MAX_RETRIES - 1:
                # Exhausted all retries without recovery
                del _pending[session_id]
                return RefundExecutionResult(
                    success=False,
                    message=(
                        f"Backend returned 503 on all {_MAX_RETRIES} attempts. "
                        "Escalated to Tier-2 for manual processing. "
                        "No refund has been issued yet."
                    ),
                    citations=["[dispute_resolution §1.2 Tier-2 Support]"],
                )

    # ── Write to DB ───────────────────────────────────────────────────────────
    refund_id = f"REF-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_conn()
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO refunds
                  (refund_id, order_id, idempotency_key, amount, status, reason, created_at)
                VALUES (?,?,?,?,?,?,?)
                """,
                (
                    refund_id, pending.order_id, idempotency_key,
                    pending.amount, "issued", pending.reason, now,
                ),
            )
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                (
                    "REFUND_ISSUED",
                    pending.order_id,
                    f"{refund_id} ${pending.amount:.2f} — {pending.reason[:100]}",
                ),
            )
    finally:
        conn.close()

    del _pending[session_id]

    chaos_prefix = " ".join(chaos_messages) + " " if chaos_messages else ""
    return RefundExecutionResult(
        success=True,
        refund_id=refund_id,
        message=(
            f"{chaos_prefix}"
            f"Refund of ${pending.amount:.2f} issued for order {pending.order_id}. "
            f"Refund ID: {refund_id}. "
            f"Funds will be returned within 5-7 business days "
            f"[refund_policy §5 Processing Timeline]."
        ),
        citations=["[refund_policy §5 Processing Timeline]"],
    )


# ── Public helpers ────────────────────────────────────────────────────────────

def get_pending(session_id: str) -> PendingRefund | None:
    return _pending.get(session_id)


def get_issued_refund_id(order_id: str) -> str | None:
    """Return the issued refund ID for an order, if one exists."""
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT refund_id FROM refunds WHERE order_id = ? AND status = 'issued' LIMIT 1",
            (order_id,),
        ).fetchone()
        return row["refund_id"] if row else None
    finally:
        conn.close()


def cancel_pending(session_id: str) -> None:
    _pending.pop(session_id, None)


def _log_guard_block(order_id: str, reason: str) -> None:
    try:
        conn = get_conn()
        with conn:
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                ("REFUND_BLOCKED", order_id, reason[:200]),
            )
        conn.close()
    except Exception:
        pass
