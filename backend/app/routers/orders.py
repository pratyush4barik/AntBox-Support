from fastapi import APIRouter
from app.database.db import get_conn
from app.models.schemas import OrderRow

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", response_model=list[OrderRow])
def list_orders():
    conn = get_conn()
    rows = conn.execute("""
        SELECT
            o.order_id,
            c.name AS customer_name,
            o.amount,
            o.status,
            r.status AS refund_status,
            o.ordered_at AS created_at
        FROM orders o
        JOIN customers c ON c.customer_id = o.customer_id
        LEFT JOIN refunds r ON r.order_id = o.order_id
        ORDER BY o.ordered_at DESC
        LIMIT 50
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]
