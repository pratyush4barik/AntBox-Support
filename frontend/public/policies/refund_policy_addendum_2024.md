# Refund Policy Addendum — 2024 Update
**Document ID:** refund_policy_addendum_2024  
**Version:** 1.0  
**Effective:** 2024-01-01  
**Amends:** refund_policy §2.1, §3.1

> This addendum partially replaces refund_policy sections 2.1 and 3.1. All other sections of refund_policy remain in effect. Where this addendum conflicts with refund_policy, this addendum takes precedence as the more recent document.

---

## 1. Extended Window for Defective Items

Effective 2024-01-01, customers reporting a manufacturing defect or damage on arrival may request a refund within **30 calendar days** of delivery, regardless of account tier.

This replaces refund_policy §2.1 for defective-item cases only. The 14-day window in refund_policy §2.1 continues to apply to non-defective returns.

**Eligibility criteria for extended window:**
- The `is_defective` flag on the order is confirmed as true, OR
- A support agent has verified a defect claim via photo evidence or carrier damage report within the 30-day window.

---

## 2. Restocking Fee — Defective Items

Effective 2024-01-01, the 15% restocking fee defined in refund_policy §3.1 is **fully waived** for all defective-item returns, regardless of how many days have passed since delivery (up to the 30-day window in §1 above).

This replaces refund_policy §3.1 for defective-item cases only.

---

## 3. Interaction with Account Tier Rules

This addendum operates independently of account_tier_rules. The more favourable rule applies:

| Scenario | Applicable Rule |
|---|---|
| Defective item, any tier, within 30 days | This addendum §1 (30-day window, no fee) |
| Non-defective, Enterprise tier, within 30 days | account_tier_rules §3.1 (30-day window, no fee) |
| Non-defective, Premium tier, within 14 days | refund_policy §2.1 + account_tier_rules §3.2 (no fee) |
| Non-defective, Standard tier, 8–14 days | refund_policy §3.1 (15% restocking fee) |
| Non-defective, Standard tier, after 14 days | Denied — refund_policy §2.1 |

---

## 4. Reason for Change

Customer complaints relating to defective items received outside the 14-day window increased by 34% in Q3 2023. This addendum aligns our policy with industry standards and reduces chargeback rates.
