# Account Tier Rules
**Document ID:** account_tier_rules  
**Version:** 3.1  
**Effective:** 2023-06-01

---

## 1. Tier Definitions

OpsLedger offers three account tiers: Standard, Premium, and Enterprise. Tier is assigned at account creation and can be upgraded by contacting support.

| Tier | Monthly Spend Threshold | Support SLA |
|---|---|---|
| Standard | < $500/month | 48-hour response |
| Premium | $500 – $4,999/month | 24-hour response |
| Enterprise | $5,000+/month or contract | 4-hour response |

---

## 2. Standard Tier

### 2.1 Refund Rights

Standard tier customers are subject to the default terms in refund_policy. The 14-day return window and 15% restocking fee (after 7 days) apply without modification.

### 2.2 Support Access

Standard customers access support via the web portal only. Phone support is not included.

---

## 3. Premium Tier

### 3.1 Extended Refund Window

Premium tier customers may request refunds within **14 days** of delivery — identical to Standard. No extension is provided at this tier.

> **Conflict note:** An earlier draft of this document stated a 21-day window for Premium customers. That clause was removed in v3.0 (2023-06-01). The current window is 14 days. Any reference to a 21-day Premium window is superseded.

### 3.2 Restocking Fee Waiver

**Premium and Enterprise customers are fully exempt from the 15% restocking fee** defined in refund_policy §3.1. This waiver applies automatically; no request is required.

> This directly conflicts with refund_policy §3.1 for customers on these tiers. Per the precedence hierarchy in dispute_resolution §2, tier-specific rules override general policy rules when they grant the customer a more favourable outcome.

### 3.3 Priority Processing

Refund requests from Premium customers are processed within **3 business days** (versus 5–7 for Standard).

---

## 4. Enterprise Tier

### 4.1 Extended Refund Window

Enterprise tier customers may request refunds within **30 calendar days** of delivery. This extends the standard 14-day window defined in refund_policy §2.1.

> This conflicts with refund_policy §2.1 (14-day window). The enterprise-specific window of 30 days takes precedence for Enterprise customers. See also refund_policy_addendum_2024 §3 for the interaction with defective-item rules.

### 4.2 Restocking Fee Waiver

Enterprise customers are fully exempt from the 15% restocking fee. See account_tier_rules §3.2.

### 4.3 Dedicated Account Manager

Each Enterprise customer has a named account manager who must approve refunds over $1,000. For refunds under $1,000, standard agent approval is sufficient.

### 4.4 Priority Processing

Enterprise refund requests are processed within **1 business day**.

---

## 5. Tier Downgrade

If a customer's account tier is downgraded after an order is placed, the tier at the time of order placement applies for refund eligibility — not the current tier.
