"""
Group 1: Conflicting-policy questions with expected citations (3 cases)

Tests that the eligibility engine and policy retriever correctly resolve
conflicts between policy documents and produce the right citations.

All rules run in backend Python code — no LLM required.
"""

import pytest
from app.tools.eligibility_engine import compute_eligibility
from app.policies.retriever import get_retriever


# ── Case 1-A ──────────────────────────────────────────────────────────────────
def test_enterprise_extended_window_overrides_standard_14_days():
    """
    Conflict: refund_policy §2.1 says 14-day window.
              account_tier_rules §4.1 says Enterprise gets 30 days.
    Resolution: tier-specific rule wins [dispute_resolution §2.1].
    Order ORD-013: Enterprise tier, delivered ~25 days ago, non-defective.
    Expected: eligible=True, 0% fee, cites account_tier_rules §4.1.
    """
    result = compute_eligibility("ORD-013")

    assert result.eligible, (
        f"Enterprise 25-day order should be eligible but got: {result.reason}"
    )
    assert result.restocking_fee_pct == 0.0, (
        f"Enterprise tier should have no restocking fee, got {result.restocking_fee_pct}%"
    )
    citations_text = " ".join(result.applicable_rules)
    assert "account_tier_rules" in citations_text, (
        f"Expected account_tier_rules citation, got: {result.applicable_rules}"
    )
    assert "4.1" in citations_text or "4.2" in citations_text, (
        f"Expected §4.1/§4.2 citation, got: {result.applicable_rules}"
    )


# ── Case 1-B ──────────────────────────────────────────────────────────────────
def test_defective_item_addendum_overrides_base_refund_policy():
    """
    Conflict: refund_policy §2.1 says 14-day window + §3.1 says 15% fee.
              refund_policy_addendum_2024 §1 extends window to 30 days for defects.
              refund_policy_addendum_2024 §2 waives fee for defects.
    Resolution: dated addendum supersedes base policy [dispute_resolution §2.1].
    Order ORD-011: defective, delivered ~18 days ago (beyond 14-day base window).
    Expected: eligible=True, 0% fee, cites the 2024 addendum.
    """
    result = compute_eligibility("ORD-011")

    assert result.eligible, (
        f"Defective item at 18 days should be eligible under addendum, got: {result.reason}"
    )
    assert result.restocking_fee_pct == 0.0, (
        f"Defective item should have no restocking fee, got {result.restocking_fee_pct}%"
    )
    citations_text = " ".join(result.applicable_rules)
    assert "refund_policy_addendum_2024" in citations_text, (
        f"Expected addendum citation for defective item, got: {result.applicable_rules}"
    )


# ── Case 1-C ──────────────────────────────────────────────────────────────────
def test_policy_conflict_retriever_surfaces_precedence_document():
    """
    When a user asks about conflicting rules, the retriever should surface
    dispute_resolution §2.1 (Precedence Hierarchy) as a highly relevant result.
    This document defines which policy wins when two rules conflict.
    """
    retriever = get_retriever()
    results, escalate = retriever.search_with_threshold(
        "which policy rule takes precedence when two rules conflict restocking fee tier",
        k=5,
    )

    assert not escalate, (
        "Conflict resolution is documented — retriever should not escalate this query"
    )
    doc_ids = [r.chunk.doc_id for r in results]
    assert "dispute_resolution" in doc_ids, (
        f"dispute_resolution should appear in results for conflict query, got: {doc_ids}"
    )
