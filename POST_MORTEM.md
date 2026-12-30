## Post-mortem
### Failure 1 — Idempotency Check in Wrong Order

- **Eval that caught it:** `test_double_click_idempotency_never_writes_two_refunds`

The problem was that when the user clicked the refund confirmation button twice, the system was checking the `_pending` state before checking the database. Because of this, the second click sometimes returned the wrong response even though the refund was already processed. 

**Fix:** In `confirm_and_execute`, I moved the database idempotency check before the `_pending` check. Now the system first checks if the refund already exists, so repeated clicks or retries don't cause confusion or duplicate refunds.

### Failure 2 — LLM Refund Amount Not Verified

- **Eval that caught it:** `test_tampered_refund_amount_blocked_by_backend_guard`

Initially, the backend was not properly verifying the refund amount suggested by the LLM. This was risky because the model could return an incorrect amount, which might lead to an over-refund or an amount that doesn't follow the actual policy.

**Fix:** I added `run_pre_stage_guards()` in `refund_executor.py`, which compares the requested refund amount with the amount calculated by `compute_eligibility()`. Now the backend verifies the amount before executing the refund, and blocks it if it doesn't match the correct value.