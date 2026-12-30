# Returns Procedure
**Document ID:** returns_procedure  
**Version:** 2.0  
**Effective:** 2023-01-01

---

## 1. Initiating a Return

### 1.1 Eligibility Check

Before accepting a return request, the agent must verify:
1. The order is in `delivered` status.
2. The request is within the applicable return window (see refund_policy §2.1 or account_tier_rules §4.1 for Enterprise).
3. No prior refund has been issued for the same order.
4. The item is not on the non-refundable list (refund_policy §6).

### 1.2 Submission

Customers submit return requests via the support portal with:
- Order ID.
- Reason for return (dropdown: Defective, Wrong Item, Changed Mind, Other).
- Condition of item.
- Photos if the item is defective.

---

## 2. Return Shipping

### 2.1 Prepaid Label

OpsLedger provides a prepaid return shipping label for:
- Defective items.
- Wrong items shipped.

### 2.2 Customer-Paid Return

The customer pays return shipping for change-of-mind returns. Shipping cost is not reimbursed unless the original error was OpsLedger's.

---

## 3. Inspection and Processing

### 3.1 Inspection on Receipt

Returned items are inspected within **2 business days** of receipt at the warehouse. If the item's condition does not match the stated reason, the refund amount may be adjusted.

### 3.2 Refund Calculation

Refund amounts are calculated in backend code according to refund_policy and account_tier_rules. Agents do not calculate refund amounts manually.

---

## 4. Return Status Tracking

Customers can track return status in the portal:

| Status | Meaning |
|---|---|
| `return_requested` | Request received, pending approval |
| `return_approved` | Prepaid label issued |
| `return_in_transit` | Item in transit back to warehouse |
| `return_received` | Warehouse received the item |
| `refund_processing` | Refund initiated |
| `refund_issued` | Refund posted to payment method |
