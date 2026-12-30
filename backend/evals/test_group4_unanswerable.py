"""
Group 4: Unanswerable questions — agent should abstain (3 cases)

Tests that the BM25 retriever correctly flags queries whose answers are
NOT in any of the 10 policy documents. The agent uses this flag to say
"I don't know" and escalate to Tier-2 instead of guessing.

Threshold: BM25 score < 4.5 (calibrated in Phase 3).
"""

import pytest
from app.policies.retriever import get_retriever


# ── Case 4-A ──────────────────────────────────────────────────────────────────
def test_cryptocurrency_refund_policy_not_in_documents():
    """
    "What is the cryptocurrency refund policy?" has no answer in any policy doc.
    Expected: should_escalate=True (top BM25 score below threshold).
    The agent must say "I don't know" and escalate.
    """
    retriever = get_retriever()
    results, escalate = retriever.search_with_threshold(
        "cryptocurrency bitcoin ethereum refund policy payment",
        k=4,
    )

    assert escalate, (
        f"Crypto policy is not in documents — should escalate. "
        f"Top score: {results[0].score if results else 0:.2f}"
    )


# ── Case 4-B ──────────────────────────────────────────────────────────────────
def test_account_password_reset_not_in_documents():
    """
    "How do I reset my password?" is an account management question
    not covered by any operational policy document.
    Expected: should_escalate=True.
    """
    retriever = get_retriever()
    results, escalate = retriever.search_with_threshold(
        "forgot password how to login reset account credentials",
        k=4,
    )

    assert escalate, (
        f"Password reset is not in documents — should escalate. "
        f"Top score: {results[0].score if results else 0:.2f}"
    )


# ── Case 4-C ──────────────────────────────────────────────────────────────────
def test_maximum_order_quantity_not_in_documents():
    """
    "What is the maximum number of items I can order?" is not documented
    in any policy. The agent must not make up a number.
    Expected: should_escalate=True.
    """
    retriever = get_retriever()
    results, escalate = retriever.search_with_threshold(
        "maximum order quantity items per purchase bulk order limit",
        k=4,
    )

    assert escalate, (
        f"Order quantity limits are not in documents — should escalate. "
        f"Top score: {results[0].score if results else 0:.2f}"
    )
