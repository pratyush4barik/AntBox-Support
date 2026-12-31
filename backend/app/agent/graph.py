"""
LangGraph ReAct agent.

Memory:  MemorySaver — conversation state persists per session_id (thread_id).
Loop cap: recursion_limit=10 — hard stop on runaway tool loops.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.prompts import SYSTEM_PROMPT
from app.chaos.engine import chaos_mode_active
from app.config import settings
from app.models.schemas import PendingAction
from app.tools.eligibility_engine import check_eligibility
from app.tools.order_lookup import order_lookup
from app.tools.policy_search import search_policies
from app.tools.refund_executor import (
    confirm_and_execute,
    current_session_id,
    execute_refund,
    get_issued_refund_id,
    get_pending,
    RefundExecutionResult,
)

# ── LangGraph / LangChain imports ─────────────────────────────────────────────
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent


@dataclass
class AgentRunResult:
    message: str
    citations: list[str] = field(default_factory=list)
    pending_action: PendingAction | None = None
    error: bool = False


# ── Build agent (once at module load) ─────────────────────────────────────────

_checkpointer = MemorySaver()
_tools = [order_lookup, check_eligibility, execute_refund, search_policies]

_llm = None  # lazy — initialised on first call


def _get_llm():
    global _llm
    if _llm is not None:
        return _llm
    if not settings.google_api_key:
        return None
    from langchain_google_genai import ChatGoogleGenerativeAI
    _llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=1,
        google_api_key=settings.google_api_key,
        model_kwargs={
            "generation_config": {
                "thinking_config": {"thinking_budget": 0}
            }
        },
    )
    return _llm


def _build_agent():
    llm = _get_llm()
    if llm is None:
        return None
    return create_react_agent(
        model=llm,
        tools=_tools,
        checkpointer=_checkpointer,
    )


_agent = None  # lazy


def _get_agent():
    global _agent
    if _agent is None:
        _agent = _build_agent()
    return _agent


# ── Public API ────────────────────────────────────────────────────────────────

def run_agent(session_id: str, user_message: str, chaos_mode: bool = False) -> AgentRunResult:
    """
    Run one turn of the agent for the given session.
    Returns the assistant reply, any citations, and a pending_action if a
    refund was staged and is awaiting confirmation.
    """
    # The database is authoritative. Do not let old process-local pending
    # state or an agent response make an already-issued refund confirmable.
    if re.search(r"\brefund\b|\bmoney back\b", user_message, re.IGNORECASE):
        order_ids = dict.fromkeys(re.findall(r"\bORD-[A-Z0-9-]+\b", user_message.upper()))
        for order_id in order_ids:
            refund_id = get_issued_refund_id(order_id)
            if refund_id:
                return AgentRunResult(
                    message=(
                        f"A refund has already been issued for order {order_id}. "
                        f"Refund ID: {refund_id}. No additional refund was staged. "
                        "[refund_policy §4.3 Refund Denial]"
                    ),
                    citations=["[refund_policy §4.3 Refund Denial]"],
                )

    agent = _get_agent()
    if agent is None:
        return AgentRunResult(
            message=(
                "Agent is not configured. "
                "Set GOOGLE_API_KEY in the repository-root .env and restart the server."
            ),
            error=True,
        )

    # Inject session + chaos context into ContextVars (read by tools)
    current_session_id.set(session_id)
    chaos_mode_active.set(chaos_mode)

    config = {
        "configurable": {"thread_id": session_id},
        "recursion_limit": 10,
    }

    # Prepend system message only on the first turn of a new session
    state = agent.get_state(config)
    existing_messages = state.values.get("messages", []) if state else []

    input_messages: list = []
    if not existing_messages:
        input_messages.append(SystemMessage(content=SYSTEM_PROMPT))
    input_messages.append(HumanMessage(content=user_message))

    try:
        result = agent.invoke({"messages": input_messages}, config=config)
    except Exception as exc:
        # Catch LangGraph's recursion-limit error (loop cap hit)
        exc_name = type(exc).__name__
        if "Recursion" in exc_name or "recursion" in str(exc).lower():
            return AgentRunResult(
                message=(
                    "Agent loop limit reached (10 iterations). "
                    "This ticket has been escalated to Tier-2 for manual review."
                ),
                error=True,
            )
        return AgentRunResult(
            message=f"Agent error: {exc}",
            error=True,
        )

    # Extract last assistant message
    # Gemini 2.5 returns content as a list of blocks: [{"type":"text","text":"..."}]
    last = result["messages"][-1]
    raw = last.content if hasattr(last, "content") else str(last)
    if isinstance(raw, list):
        reply = "\n".join(
            block.get("text", "") for block in raw
            if isinstance(block, dict) and block.get("type") == "text"
        ).strip() or str(raw)
    else:
        reply = str(raw)

    # Extract citations from any tool messages in this turn
    citations = _extract_citations(result["messages"][len(existing_messages):])

    # Check if a refund was staged
    pending = get_pending(session_id)
    pending_action: PendingAction | None = None
    if pending:
        pending_action = PendingAction(
            idempotency_key=pending.idempotency_key,
            label=f"Refund ${pending.amount:.2f} for order {pending.order_id}",
            detail=pending.reason[:120],
        )

    return AgentRunResult(
        message=reply,
        citations=citations,
        pending_action=pending_action,
    )


def confirm_refund(session_id: str, idempotency_key: str) -> AgentRunResult:
    """Execute a staged refund after the user has clicked Confirm."""
    result: RefundExecutionResult = confirm_and_execute(session_id, idempotency_key)
    return AgentRunResult(
        message=result.message,
        citations=result.citations,
        error=not result.success,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_citations(messages: list) -> list[str]:
    """
    Pull [doc §section] citations from tool message content (JSON strings).
    """
    from langchain_core.messages import ToolMessage
    citations: list[str] = []
    seen: set[str] = set()

    for msg in messages:
        if not isinstance(msg, ToolMessage):
            continue
        try:
            data = json.loads(msg.content)
        except (json.JSONDecodeError, TypeError):
            continue
        for rule in data.get("applicable_rules", []):
            if rule not in seen:
                citations.append(rule)
                seen.add(rule)

    return citations
