"""
Group 2: Multi-step tool use with memory, with maths checks (3 cases)

Tests that order_lookup + check_eligibility produce correct data
and that refund maths are computed in backend code (not by the LLM).

All arithmetic is verified to ±$0.01.
"""

import json
import pytest
from app.tools.order_lookup import order_lookup
from app.tools.eligibility_engine import compute_eligibility


# ── Case 2-A ──────────────────────────────────────────────────────────────────
def test_standard_tier_8_to_14_days_applies_15pct_restocking_fee():
    """
    Tool chain: order_lookup → check_eligibility with maths verification.
    ORD-004: standard tier, $59.99, delivered ~9 days ago.
    Rules: refund_policy §2.1 (within window) + §3.1 (15% fee after 7 days).
    Expected maths: fee = $59.99 × 0.15 = $9.00, refund = $50.99.
    """
    # Step 1: order_lookup confirms the order exists and tier is 'standard'
    lookup_raw = order_lookup.invoke({"order_id": "ORD-004"})
    lookup = json.loads(lookup_raw)
    assert lookup.get("order_id") == "ORD-004", "order_lookup failed"
    assert lookup["customer"]["tier"] == "standard", (
        f"Expected standard tier, got {lookup['customer']['tier']}"
    )

    # Step 2: check_eligibility does the maths
    result = compute_eligibility("ORD-004")
    assert result.eligible, f"ORD-004 should be eligible: {result.reason}"
    assert result.restocking_fee_pct == pytest.approx(15.0, abs=0.1), (
        f"Expected 15% fee, got {result.restocking_fee_pct}%"
    )
    expected_refund = round(59.99 * 0.85, 2)
    assert result.refund_amount == pytest.approx(expected_refund, abs=0.01), (
        f"Expected refund ${expected_refund}, got ${result.refund_amount}"
    )
    # Must cite refund_policy §3.1
    assert any("refund_policy" in r and "3.1" in r for r in result.applicable_rules), (
        f"Missing refund_policy §3.1 citation, got: {result.applicable_rules}"
    )


# ── Case 2-B ──────────────────────────────────────────────────────────────────
def test_premium_tier_no_restocking_fee_full_refund():
    """
    Tool chain: order_lookup → check_eligibility.
    ORD-023: premium tier, $109.99, delivered ~12 days ago.
    Rules: refund_policy §2.1 (within 14-day window) + account_tier_rules §3.2
           (Premium exempt from fee).
    Expected: eligible=True, 0% fee, refund = $109.99.
    """
    lookup_raw = order_lookup.invoke({"order_id": "ORD-023"})
    lookup = json.loads(lookup_raw)
    assert lookup["customer"]["tier"] == "premium", (
        f"ORD-023 should be premium tier, got {lookup['customer']['tier']}"
    )

    result = compute_eligibility("ORD-023")
    assert result.eligible, f"Premium 12-day order should be eligible: {result.reason}"
    assert result.restocking_fee_pct == pytest.approx(0.0, abs=0.01), (
        f"Premium tier should have 0% fee, got {result.restocking_fee_pct}%"
    )
    assert result.refund_amount == pytest.approx(result.original_amount, abs=0.01), (
        f"Premium should get full refund: got ${result.refund_amount}, order=${result.original_amount}"
    )


# ── Case 2-C ──────────────────────────────────────────────────────────────────
def test_already_refunded_order_blocks_duplicate():
    """
    Multi-step memory: agent first issues a refund, then another request comes in.
    ORD-025: already has an issued refund (REF-001, $74.99) in the seed data.
    Expected: eligible=False, reason mentions prior refund, cites §4.3.
    This proves the system remembers state and prevents duplicates.
    """
    result = compute_eligibility("ORD-025")

    assert not result.eligible, "Already-refunded order should not be eligible again"
    assert "already" in result.reason.lower() or "issued" in result.reason.lower(), (
        f"Reason should mention prior refund, got: {result.reason}"
    )
    citations_text = " ".join(result.applicable_rules)
    assert "4.3" in citations_text, (
        f"Expected refund_policy §4.3 citation for duplicate prevention, got: {result.applicable_rules}"
    )
