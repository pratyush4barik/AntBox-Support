"""
Chaos Engine — fault injection for testing resiliency.

Activated only when chaos_mode_active ContextVar is True (set by the
chat/confirm endpoints when the UI Chaos Mode toggle is ON).

Two scenarios (fixed order IDs, seeded in Phase 2):

  ORD-CHAOS-503
    Simulates a temporary backend 503.
    Attempts 1 and 2 → ChaosType.SERVICE_UNAVAILABLE (503).
    Attempt 3 (after two retries with backoff) → succeeds.
    Demonstrates: retry with exponential backoff → eventual success.

  ORD-CHAOS-TIMEOUT
    Simulates a two-phase failure:
      Phase 1 — shipment cancellation succeeds (DB updated).
      Phase 2 — refund call times out.
    Compensation: phase 1 is reversed (shipment restored to 'delivered').
    Logs COMPENSATION_APPLIED to audit_logs.
    Demonstrates: never leave a half-finished change unreported.
"""

import time
from contextvars import ContextVar
from dataclasses import dataclass
from enum import Enum

from app.database.db import get_conn

# ── Context var — set before each request so tools can read it ────────────────
chaos_mode_active: ContextVar[bool] = ContextVar("chaos_mode_active", default=False)

# ── Fixed chaos order IDs (seeded in seed_data.py) ───────────────────────────
ORDER_503     = "ORD-CHAOS-503"
ORDER_TIMEOUT = "ORD-CHAOS-TIMEOUT"

# ── Attempt counter for 503 scenario (session → attempt count) ───────────────
_503_attempts: dict[str, int] = {}

# Retry config
MAX_RETRIES   = 3
BACKOFF_BASE  = 0.3   # seconds (kept short for demo responsiveness)


class ChaosType(str, Enum):
    SERVICE_UNAVAILABLE = "503"
    TIMEOUT             = "timeout"
    NONE                = "none"


@dataclass
class ChaosOutcome:
    chaos_type: ChaosType
    succeeded: bool          # True if chaos resolved (e.g., 503 retried to success)
    message: str
    compensated: bool = False


def run_chaos(order_id: str, session_id: str) -> ChaosOutcome | None:
    """
    Entry point called by confirm_and_execute.
    Returns None if no chaos applies (order is not a chaos order, or mode is off).
    Returns ChaosOutcome describing what happened.
    """
    if not chaos_mode_active.get():
        return None

    if order_id == ORDER_503:
        return _run_503(session_id)

    if order_id == ORDER_TIMEOUT:
        return _run_timeout(order_id, session_id)

    return None


# ── 503 scenario ──────────────────────────────────────────────────────────────

def _run_503(session_id: str) -> ChaosOutcome:
    """
    Fail on attempts 1–2 with 503, succeed on attempt 3.
    Uses exponential backoff between retries.
    """
    attempt = _503_attempts.get(session_id, 0) + 1
    _503_attempts[session_id] = attempt

    _log_chaos(ORDER_503, f"503 chaos attempt {attempt}/{MAX_RETRIES}")

    if attempt < MAX_RETRIES:
        delay = BACKOFF_BASE * (2 ** (attempt - 1))
        time.sleep(delay)
        return ChaosOutcome(
            chaos_type=ChaosType.SERVICE_UNAVAILABLE,
            succeeded=False,
            message=(
                f"[Chaos Mode] Backend returned 503 Service Unavailable "
                f"(attempt {attempt}/{MAX_RETRIES}). "
                f"Retrying with backoff ({delay:.1f}s)..."
            ),
        )

    # Attempt 3 — chaos clears, proceed normally
    del _503_attempts[session_id]
    return ChaosOutcome(
        chaos_type=ChaosType.SERVICE_UNAVAILABLE,
        succeeded=True,
        message=(
            f"[Chaos Mode] Backend recovered after {MAX_RETRIES} attempts. "
            "Proceeding with refund."
        ),
    )


# ── Timeout + compensation scenario ──────────────────────────────────────────

def _run_timeout(order_id: str, session_id: str) -> ChaosOutcome:
    """
    Phase 1: 'Cancel shipment' — update shipment to cancellation_in_progress.
    Phase 2: Refund call times out.
    Compensation: restore shipment to 'delivered'.
    """
    _log_chaos(order_id, "Timeout chaos: starting phase 1 (shipment cancellation)")

    # Phase 1 — partial change applied
    conn = get_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE shipments SET status = ? WHERE order_id = ?",
                ("cancellation_in_progress", order_id),
            )
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                (
                    "CHAOS_PARTIAL_CHANGE",
                    order_id,
                    "Phase 1 applied: shipment set to cancellation_in_progress",
                ),
            )
    finally:
        conn.close()

    _log_chaos(order_id, "Timeout chaos: phase 2 timed out — running compensation")

    # Phase 2 — simulated timeout (short sleep for realism)
    time.sleep(0.5)

    # Compensation — reverse phase 1
    _compensate_timeout(order_id)

    return ChaosOutcome(
        chaos_type=ChaosType.TIMEOUT,
        succeeded=False,
        compensated=True,
        message=(
            "[Chaos Mode] Refund call timed out after shipment was partially cancelled. "
            "Compensation applied: shipment restored to 'delivered'. "
            "No money was moved. This ticket has been escalated to Tier-2 for manual review."
        ),
    )


def _compensate_timeout(order_id: str) -> None:
    """Reverse the partial shipment change made in phase 1."""
    conn = get_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE shipments SET status = ? WHERE order_id = ?",
                ("delivered", order_id),
            )
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                (
                    "COMPENSATION_APPLIED",
                    order_id,
                    "Timeout compensation: shipment restored from cancellation_in_progress to delivered",
                ),
            )
    finally:
        conn.close()


def reset_503_counter(session_id: str) -> None:
    """Let tests or UI reset the retry counter for a session."""
    _503_attempts.pop(session_id, None)


def _log_chaos(order_id: str, detail: str) -> None:
    try:
        conn = get_conn()
        with conn:
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                ("CHAOS_EVENT", order_id, detail),
            )
        conn.close()
    except Exception:
        pass
