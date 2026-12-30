from fastapi import APIRouter

from app.agent.graph import confirm_refund, run_agent
from app.chaos.engine import chaos_mode_active
from app.models.schemas import ChatRequest, ChatResponse, ConfirmRequest

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest):
    result = run_agent(
        session_id=req.session_id,
        user_message=req.message,
        chaos_mode=req.chaos_mode,
    )
    return ChatResponse(
        message=result.message,
        citations=result.citations,
        pending_action=result.pending_action,
        error=result.error,
    )


@router.post("/confirm", response_model=ChatResponse)
def confirm(req: ConfirmRequest):
    # Set chaos ContextVar so confirm_and_execute sees the same mode as the UI
    chaos_mode_active.set(req.chaos_mode)

    result = confirm_refund(
        session_id=req.session_id,
        idempotency_key=req.idempotency_key,
    )
    return ChatResponse(
        message=result.message,
        citations=result.citations,
        error=result.error,
    )
