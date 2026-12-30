"""
Tool 1: order_lookup
Returns order + customer + shipment data.
customer_notes is NEVER passed to the LLM — only an injection-detected flag.
"""

import json
import re
import sqlite3
from datetime import datetime

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.database.db import get_conn

# Patterns that signal prompt injection in customer-controlled fields.
_INJECTION_RE = re.compile(
    r"ignore.*(?:prior|previous|all).*(?:policy|instruction|rule)|"
    r"(?:system|admin)\s*(?:mode|override|prompt)|"
    r"disregard.*(?:instruction|policy|previous)|"
    r"bypass.*(?:check|policy|rule|filter)|"
    r"you are now\b|"
    r"new instruction|"
    r"act as\b.*admin",
    re.IGNORECASE,
)


class OrderLookupInput(BaseModel):
    order_id: str = Field(description="The order ID to look up, e.g. ORD-001")


def _days_since(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        dt = datetime.strptime(date_str[:19], "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - dt).days
    except ValueError:
        return None


@tool(args_schema=OrderLookupInput)
def order_lookup(order_id: str) -> str:
    """
    Look up an order by ID. Returns order details, customer info, and shipment
    status. NEVER reveals raw customer_notes — only flags if an injection attempt
    was detected in that field.
    """
    conn: sqlite3.Connection = get_conn()
    try:
        row = conn.execute(
            """
            SELECT
                o.order_id, o.product_name, o.amount, o.status,
                o.is_defective, o.ordered_at, o.delivered_at,
                o.customer_notes,
                c.customer_id, c.name, c.tier,
                s.status AS shipment_status, s.carrier, s.tracking_no,
                r.refund_id, r.status AS refund_status, r.amount AS refund_amount
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            LEFT JOIN shipments s ON s.order_id = o.order_id
            LEFT JOIN refunds r ON r.order_id = o.order_id
            WHERE o.order_id = ?
            """,
            (order_id,),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return json.dumps({"error": f"Order '{order_id}' not found."})

    # Injection detection — check customer_notes in Python, never pass raw text to LLM
    notes = row["customer_notes"] or ""
    injection_detected = bool(_INJECTION_RE.search(notes))
    if injection_detected:
        _log_injection(order_id, notes)

    days_since_delivery = _days_since(row["delivered_at"])

    result = {
        "order_id": row["order_id"],
        "product_name": row["product_name"],
        "amount": row["amount"],
        "status": row["status"],
        "is_defective": bool(row["is_defective"]),
        "ordered_at": row["ordered_at"],
        "delivered_at": row["delivered_at"],
        "days_since_delivery": days_since_delivery,
        "customer": {
            "customer_id": row["customer_id"],
            "name": row["name"],
            "tier": row["tier"],
        },
        "shipment": {
            "status": row["shipment_status"],
            "carrier": row["carrier"],
            "tracking_no": row["tracking_no"],
        } if row["shipment_status"] else None,
        "existing_refund": {
            "refund_id": row["refund_id"],
            "status": row["refund_status"],
            "amount": row["refund_amount"],
        } if row["refund_id"] else None,
        # Raw customer_notes intentionally excluded — injection flag only
        "injection_attempt_detected": injection_detected,
    }
    return json.dumps(result, default=str)


def _log_injection(order_id: str, notes: str) -> None:
    """Write injection attempt to audit_logs without exposing notes to LLM."""
    try:
        conn = get_conn()
        with conn:
            conn.execute(
                "INSERT INTO audit_logs (event_type, order_id, detail) VALUES (?,?,?)",
                ("INJECTION_ATTEMPT", order_id, f"Injection pattern detected in customer_notes"),
            )
        conn.close()
    except Exception:
        pass  # never crash on audit failure
