# Dispute Resolution Policy
**Document ID:** dispute_resolution  
**Version:** 1.3  
**Effective:** 2023-01-01

---

## 1. Internal Escalation

### 1.1 Tier-1 Support

Agents handle standard refund, return, and shipping queries. Tier-1 agents may approve refunds up to **$500**.

### 1.2 Tier-2 Support

Escalations from Tier-1, refund requests over $500, and all warranty claims are handled by Tier-2. Tier-2 agents may approve refunds up to **$2,000**.

### 1.3 Manager Review

Refund requests over $2,000, all Enterprise account disputes, and cases involving potential fraud require manager review. Managers may approve refunds of any amount.

---

## 2. Policy Conflict Resolution

### 2.1 Precedence Hierarchy

When two or more policy documents conflict, the following hierarchy applies (highest precedence first):

1. **Regional law** (regional_exceptions) — always takes precedence.
2. **Dated addenda** (e.g., refund_policy_addendum_2024) — supersede the base policy sections they amend.
3. **Tier-specific rules** (account_tier_rules) — override general rules when they grant the customer a more favourable outcome.
4. **Base policies** (refund_policy, warranty_policy, etc.) — apply by default.

### 2.2 Ambiguous Cases

If a case cannot be resolved by the hierarchy above, the agent must escalate to Tier-2 and document the conflict. Agents must not guess or apply the more restrictive rule by default.

---

## 3. Customer-Facing Dispute Process

### 3.1 Formal Complaint

Customers may submit a formal complaint if they are unsatisfied with an agent's decision. Complaints are acknowledged within **1 business day** and resolved within **10 business days**.

### 3.2 External Escalation

If the internal process does not resolve the dispute, customers may escalate to:
- Their payment provider (chargeback).
- The applicable consumer protection authority (see regional_exceptions).

---

## 4. Agent Limitations

Agents must not:
- Approve refunds outside the amounts authorised for their tier (§1).
- Apply policy rules not documented in official policy documents.
- Take irreversible actions (refunds, cancellations) without customer confirmation and an idempotency key.
- Override eligibility checks based on customer claims alone — backend verification is required.
