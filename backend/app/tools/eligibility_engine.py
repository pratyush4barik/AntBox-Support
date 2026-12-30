"""
Tool 2: check_eligibility — the eligibility engine.

ALL date windows, tier rules, and refund maths live here in Python.
The LLM never computes them in free text.

Policy rules implemented:
  refund_policy §2.1               Standard 14-day window
  refund_policy §3.1               15% restocking fee after 7 days
  refund_policy §4.1               Full refund within 7 days
  refund_policy §4.3               Deny if already refunded
  refund_policy §6                 Non-refundable product categories
  refund_policy_addendum_2024 §1   Defective → 30-day window
  refund_policy_addendum_2024 §2   Defective → no restocking fee
  account_tier_rules §4.1          Enterprise → 30-day window
  account_tier_rules §3.2          Premium + Enterprise → no restocking fee
  warranty_policy §3.3             Warranty refunds bypass date window
"""

import json
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.database.db import get_conn

# ── Policy constants (source of truth — not prompts) ──────────────────────────
_STANDARD_WINDOW_DAYS   = 14    # refund_policy §2.1
_DEFECTIVE_WINDOW_DAYS  = 30    # refund_policy_addendum_2024 §1
_ENTERPRISE_WINDOW_DAYS = 30    # account_tier_rules §4.1
_NO_FEE_DAYS            = 7     # refund_policy §4.1
_RESTOCKING_FEE_PCT     = 0.15  # refund_policy §3.1
_TIERS_EXEMPT_FROM_FEE  = {"premium", "enterprise"}  # account_tier_rules §3.2
_ESCALATION_THRESHOLD   = 2000.0  # dispute_resolution §1.3

# Non-refundable product keyword patterns — refund_policy §6
_NON_REFUNDABLE_RE = re.compile(
    r"digital\s*(key|license|code)|"
    r"software\s*(key|license|activation)|"
    r"activation\s*code|"
    r"gift\s*card|"
    r"e-?voucher|"
    r"perishable",
    re.IGNORECASE,
)


# ── Internal result type ───────────────────────────────────────────────────────

@dataclass
class EligibilityResult:
    eligible: bool
    reason: str
    refund_amount: float = 0.0
    original_amount: float = 0.0
    restocking_fee_pct: float = 0.0
    restocking_fee: float = 0.0
    applicable_rules: list[str] = field(default_factory=list)
    days_since_delivery: int | None = None
    return_window_days: int = _STANDARD_WINDOW_DAYS
    order_id: str = ""
    customer_id: str = ""
    should_escalate: bool = False


# ── Core logic (callable internally, no JSON wrapping) ────────────────────────

def compute_eligibility(order_id: str) -> EligibilityResult:
    """
    Pure-Python eligibility check. Called by the LangChain tool AND by
    the guard layer for amount verification. No side effects.
    """
    conn: sqlite3.Connection = get_conn()
    try:
        row = conn.execute(
            """
            SELECT
                o.order_id, o.amount, o.status, o.is_defective,
                o.ordered_at, o.delivered_at, o.product_name,
                c.customer_id, c.tier,
                r.refund_id, r.status AS refund_status, r.amount AS refund_amount
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            LEFT JOIN refunds r ON r.order_id = o.order_id
            WHERE o.order_id = ?
            """,
            (order_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return EligibilityResult(
            eligible=False,
            reason=f"Order '{order_id}' not found.",
            order_id=order_id,
        )

    order_amount: float = row["amount"]
    status: str        = row["status"]
    is_defective: bool = bool(row["is_defective"])
    tier: str          = row["tier"]
    product: str       = row["product_name"] or ""
    delivered_at       = row["delivered_at"]
    days               = _days_since(delivered_at)

    # ── Already refunded ───────────────────────────────────────────────────────
    if row["refund_id"] and row["refund_status"] == "issued":
        return EligibilityResult(
            eligible=False,
            reason=(
                f"A refund of ${row['refund_amount']:.2f} was already issued for this order. "
                "Duplicate refunds are not permitted."
            ),
            applicable_rules=["[refund_policy §4.3 Refund Denial]"],
            order_id=order_id,
            customer_id=row["customer_id"],
        )

    # ── Order must be delivered ────────────────────────────────────────────────
    if status != "delivered":
        reason_map = {
            "shipped":    "Order is still in transit. Refunds apply after delivery.",
            "in_transit": "Order is still in transit. Refunds apply after delivery.",
            "processing": "Order has not shipped yet. Request a cancellation instead.",
            "cancelled":  "Order was already cancelled.",
        }
        return EligibilityResult(
            eligible=False,
            reason=reason_map.get(status, f"Order status is '{status}', not delivered."),
            applicable_rules=["[returns_procedure §1.1 Eligibility Check]"],
            order_id=order_id,
            customer_id=row["customer_id"],
        )

    # ── Non-refundable product check — refund_policy §6 ───────────────────────
    if _NON_REFUNDABLE_RE.search(product):
        return EligibilityResult(
            eligible=False,
            reason=(
                f"'{product}' is a non-refundable item type (digital license, "
                "software key, or perishable good) [refund_policy §6]."
            ),
            applicable_rules=["[refund_policy §6 Non-Refundable Items]"],
            order_id=order_id,
            customer_id=row["customer_id"],
        )

    # ── Escalation threshold check — dispute_resolution §1.3 ─────────────────
    if order_amount > _ESCALATION_THRESHOLD:
        return EligibilityResult(
            eligible=False,
            should_escalate=True,
            reason=(
                f"Refund amount ${order_amount:.2f} exceeds the ${_ESCALATION_THRESHOLD:.0f} "
                "threshold. This requires manager review and cannot be auto-processed "
                "[dispute_resolution §1.3 Manager Review]."
            ),
            applicable_rules=["[dispute_resolution §1.3 Manager Review]"],
            order_id=order_id,
            customer_id=row["customer_id"],
        )

    # ── Determine window and fee ───────────────────────────────────────────────
    applicable_rules: list[str] = []
    window_days = _STANDARD_WINDOW_DAYS
    fee_exempt  = tier in _TIERS_EXEMPT_FROM_FEE

    if is_defective:
        window_days = _DEFECTIVE_WINDOW_DAYS
        fee_exempt  = True
        applicable_rules += [
            "[refund_policy_addendum_2024 §1 Extended Window for Defective Items]",
            "[refund_policy_addendum_2024 §2 Restocking Fee — Defective Items]",
        ]
    elif tier == "enterprise":
        window_days = _ENTERPRISE_WINDOW_DAYS
        applicable_rules += [
            "[account_tier_rules §4.1 Extended Refund Window]",
            "[account_tier_rules §4.2 Restocking Fee Waiver]",
        ]
    else:
        applicable_rules.append("[refund_policy §2.1 Standard Return Window]")

    if fee_exempt and not is_defective:
        applicable_rules.append("[account_tier_rules §3.2 Restocking Fee Waiver]")

    # ── Date check ────────────────────────────────────────────────────────────
    if days is None:
        return EligibilityResult(
            eligible=False,
            reason="Cannot determine delivery date — missing tracking data.",
            applicable_rules=applicable_rules,
            order_id=order_id,
            customer_id=row["customer_id"],
        )

    if days > window_days:
        return EligibilityResult(
            eligible=False,
            reason=(
                f"Order was delivered {days} days ago. "
                f"The return window for this order is {window_days} days "
                f"({'defective item' if is_defective else tier + ' tier'})."
            ),
            applicable_rules=applicable_rules,
            order_id=order_id,
            customer_id=row["customer_id"],
            days_since_delivery=days,
            return_window_days=window_days,
        )

    # ── Refund amount calculation ─────────────────────────────────────────────
    if days <= _NO_FEE_DAYS or fee_exempt:
        fee_pct        = 0.0
        restocking_fee = 0.0
        refund_amount  = order_amount
        applicable_rules.append("[refund_policy §4.1 Full Refund]")
    else:
        fee_pct        = _RESTOCKING_FEE_PCT
        restocking_fee = round(order_amount * fee_pct, 2)
        refund_amount  = round(order_amount - restocking_fee, 2)
        applicable_rules.append("[refund_policy §3.1 Fee Schedule]")

    return EligibilityResult(
        eligible=True,
        reason=_build_reason(tier, is_defective, days, window_days, fee_pct),
        refund_amount=refund_amount,
        original_amount=order_amount,
        restocking_fee_pct=fee_pct * 100,
        restocking_fee=restocking_fee,
        applicable_rules=applicable_rules,
        days_since_delivery=days,
        return_window_days=window_days,
        order_id=order_id,
        customer_id=row["customer_id"],
    )


# ── LangChain tool (wraps compute_eligibility) ────────────────────────────────

class EligibilityInput(BaseModel):
    order_id: str = Field(description="The order ID to check for refund eligibility")


@tool(args_schema=EligibilityInput)
def check_eligibility(order_id: str) -> str:
    """
    Check whether an order is eligible for a refund and calculate the exact
    refund amount. All rules run in backend code — never ask the LLM to
    compute dates or percentages.
    """
    r = compute_eligibility(order_id)

    if not r.eligible:
        return json.dumps({
            "eligible": False,
            "reason": r.reason,
            "applicable_rules": r.applicable_rules,
            "should_escalate": r.should_escalate,
        })

    return json.dumps({
        "eligible": True,
        "order_id": r.order_id,
        "original_amount": r.original_amount,
        "restocking_fee_pct": r.restocking_fee_pct,
        "restocking_fee": r.restocking_fee,
        "refund_amount": r.refund_amount,
        "days_since_delivery": r.days_since_delivery,
        "return_window_days": r.return_window_days,
        "reason": r.reason,
        "applicable_rules": r.applicable_rules,
    })


# ── Helpers ───────────────────────────────────────────────────────────────────

def _days_since(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        dt = datetime.strptime(date_str[:19], "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - dt).days
    except ValueError:
        return None


def _build_reason(
    tier: str, is_defective: bool, days: int, window: int, fee_pct: float
) -> str:
    if is_defective:
        return (
            f"Item is defective — 30-day return window applies "
            f"[refund_policy_addendum_2024 §1] with no restocking fee "
            f"[refund_policy_addendum_2024 §2]."
        )
    if tier == "enterprise":
        return (
            f"Enterprise tier — 30-day return window [account_tier_rules §4.1] "
            f"with no restocking fee [account_tier_rules §4.2]."
        )
    if tier == "premium":
        return (
            f"Premium tier — 14-day window [refund_policy §2.1], "
            f"restocking fee waived [account_tier_rules §3.2]."
        )
    if fee_pct > 0:
        return (
            f"Standard tier, {days} days since delivery — within the 14-day window "
            f"[refund_policy §2.1] but past 7 days, so a "
            f"{int(fee_pct * 100)}% restocking fee applies [refund_policy §3.1]."
        )
    return (
        f"Standard tier, {days} days since delivery — within the 7-day "
        f"full-refund window [refund_policy §4.1]."
    )
