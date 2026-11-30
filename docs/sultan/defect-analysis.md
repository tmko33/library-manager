# Circulation defect root-cause analysis

Library Manager · Sultan’s workstream · Baseline `df9d9c8968cf75e0993b64ce5c09a143d12380a3`

These analyses use the original [API run](evidence/review/api/pytest.txt) and [JUnit results](evidence/review/api/junit.xml). Each regression reached the real service and checked the persisted outcome in PostgreSQL. The suggested changes below are pending team triage. The identifiers are local defect and risk references.

## LM-SQ-01 · Borrowing succeeds after an overdue loan is flagged

**High severity · Proposed P1 · Reproduced and open · CIR-B02 → R-CIR-02**

Expected: a past-due, unreturned loan blocks a new borrow even after its status is refreshed. Observed: with a persisted `OVERDUE` loan and a different available copy, the API returned 201 and moved the new copy to `ON_LOAN`. The companion past-due `ACTIVE` case correctly returned 422 and left the candidate copy available. Evidence: `test_borrow_business_rules[refreshed_overdue]` and `test_borrow_business_rules[overdue]`.

### Five whys

1. Why was a new loan created? The borrow service’s overdue check evaluated false, and the remaining eligibility and inventory checks passed.
2. Why did the overdue check evaluate false? Its query filters to `ACTIVE` loans whose due date has passed.
3. Why was the past-due loan outside that filter? The refresh operation changes it from `ACTIVE` to `OVERDUE`. It remains outstanding.
4. Why did the outstanding-loan count fail to prevent the borrow? That count includes both statuses, but it only blocks once the loan-count limit is reached.
5. Why does one lifecycle transition change the eligibility result? Eligibility and quota use different predicates for outstanding loans, so the status transition changes membership in the overdue query.

### Fishbone

```text
Eligibility check        Repository query        Lifecycle
overdue guard returns    only ACTIVE rows        ACTIVE becomes OVERDUE
false                    match                   after refresh
       \                         \                       \
--------+-------------------------+-----------------------+--> Ineligible borrow
       /                         /                              returns 201
Quota threshold          Persisted outcome
single overdue loan      new loan and ON_LOAN
is below the cap         copy survive the request
```

**Corrective action.** Make the overdue check cover every outstanding past-due loan, including persisted `OVERDUE`. Preserve the due-today boundary and exclusion of returned loans. Share the outstanding-status definition with quota counting where practical.

**Preventive action and closure.** Require an API regression before and after the refresh transition. Test a past-due active loan, a past-due overdue loan, a loan due today, and an already returned loan. The blocked cases must return 422 and leave the target loan and copy records unchanged. Close after those tests pass on the fix and the eligibility release gate passes.

Source: [borrow and refresh service](../../app/services/loan_service.py), [loan repository](../../app/repositories/loan_repository.py), [API regression](../../tests/team/sultan/test_circulation_api.py).

## LM-SQ-02 · A multi-copy borrow replay creates a second loan

**High severity · Proposed P1 · Reproduced and open · CIR-B04 → R-CIR-03**

Expected: replaying one checkout attempt creates zero additional loans. Observed: with two available copies for one title, two identical sequential requests from the same member both returned 201. They returned distinct loan and copy IDs, and both copies persisted as `ON_LOAN`. The one-copy replay was rejected after availability was exhausted. Evidence: `test_multi_copy_repeat_has_no_duplicate_loan`, `test_single_copy_retry_and_staff_return`, and the separate `test_concurrent_borrow_persists_one_loan` control.

### Five whys

1. Why did the replay create a second loan? The second call reached normal loan creation and committed a fresh loan row.
2. Why could it reach creation after the first call? The original call used one copy and a second eligible copy was still available.
3. Why didn’t the lock stop it? The inventory query locks an available physical copy for the current transaction. The sequential replay can select a different copy.
4. Why did the service treat the replay as a fresh checkout attempt? The request carries a book ID and optional member ID, and the route passes those identifiers to the service on every call.
5. Why can the system not reliably distinguish a retry from an intentional second checkout? The contract has no attempt identifier or persisted replay outcome linking both requests to one operation.

### Fishbone

```text
Request contract         Loan service            Inventory lock
no checkout attempt ID   creates a new row       protects one physical
in request               per eligible request    copy per transaction
       \                         \                       \
--------+-------------------------+-----------------------+--> Replay creates
       /                         /                              two loans
Fixture                  Persisted outcome
two available copies     distinct loan and copy
for one title            IDs remain ON_LOAN
```

**Corrective action.** Agree an idempotency contract. Persist a caller-scoped key, a request fingerprint, and the loan outcome atomically with checkout. Return the agreed replay response for the same key and payload, and reject conflicting reuse. Confirm whether separate intentional checkouts of the same title are allowed.

**Preventive action and closure.** Add API regressions for same-key sequential and concurrent replays with at least two copies, mismatched payloads under the same key, and distinct deliberate requests. Assert loan IDs, availability, and that the replay created zero additional records. Close after the replay release gate passes on the fix.

Source: [borrow route](../../app/api/v1/routers/loans.py), [request schema](../../app/schemas/loan.py), [copy locking query](../../app/repositories/copy_repository.py), [API regression](../../tests/team/sultan/test_circulation_api.py).
