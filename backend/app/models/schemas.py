from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    session_id: str
    message: str
    chaos_mode: bool = False


class ConfirmRequest(BaseModel):
    session_id: str
    idempotency_key: str
    chaos_mode: bool = False


class PendingAction(BaseModel):
    idempotency_key: str
    label: str
    detail: str


class ChatResponse(BaseModel):
    message: str
    citations: list[str] = []
    pending_action: Optional[PendingAction] = None
    error: bool = False


class OrderRow(BaseModel):
    order_id: str
    customer_name: str
    amount: float
    status: str
    refund_status: Optional[str] = None
    created_at: str
