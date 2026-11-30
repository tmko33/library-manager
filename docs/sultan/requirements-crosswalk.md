# Team requirements crosswalk

The exact wording comes from section 1 of the 29 November Library Manager SQE Project Log. The log marks FR1–FR13 as draft for team approval. Sultan’s baseline runs used application commit `df9d9c8`. The separate FR1 retest used the frontend at `87f2bdb`.

| Team ID | Draft requirement: the system shall… | Test or owner | Evidence and limits |
| --- | --- | --- | --- |
| FR1 | after signing in from a book page, return the visitor to that page | CIR-B01 · UC03-A1 | Baseline failed. The identical UC03-A1 passed with the frontend from team fix commit `87f2bdb` and the baseline APIs. |
| FR2 | when an eligible member borrows a title with an available copy, save an active loan due 14 days later and mark the copy on loan | CIR-B01 · generated borrow inputs · UC03-M/A2 | Passed. Verified a 14-day due date, persisted active loan, and on-loan copy. |
| FR3 | refuse a loan, saving nothing, when the member has 5 active loans, an overdue loan or an unpaid fine | CIR-B02 · active-loan boundary and borrow rules · UC03-E1/E2 | Fails for a persisted OVERDUE loan (LM-SQ-01). The five-loan cap, unpaid fine, and past-due ACTIVE cases passed. |
| FR4 | refuse a loan to a deactivated account or an expired membership; a membership is valid on its expiry date | CIR-B02 · membership boundary · test_fr4_deactivated_member_cannot_borrow | Passed. Expiry yesterday, today and tomorrow were exercised. A deactivated member and delegated borrowing for that member were both rejected without new records. |
| FR5 | while members are waiting for a title, let only the first in the queue borrow it and mark that reservation fulfilled | CIR-B03 · test_fr5_fr9_fifo_and_hold_boundary | Passed. Created two queue entries through the API. The later member was refused while the first hold was valid. The eligible reservation became fulfilled. |
| FR6 | when no copy is available, refuse the loan and let an active member join the waiting queue | CIR-B03 · test_fr6_generated_reservation_inputs | Passed. An unavailable borrow was refused, valid reservation requests created one pending record, and rejected requests created none. |
| FR7 | record the return of an open loan (return date, loan returned, copy available) and refuse a second return | CIR-R01 and CIR-R03 · UC04-M/E1 · live HTTP and database readback | Passed. Return date and state persisted, the copy became available, and a second return was rejected without another write. |
| FR8 | create one pending fine of 0.50 per day overdue for a late return, and none for a return on or before the due date | CIR-R02 · test_return_fine_boundary · UC04-A1 | Passed. A late return persisted exactly one pending fine at 0.50 per day. On-time and early returns produced none. |
| FR9 | on return, hold the title for the first waiting member for 3 days; an expired hold loses its priority | CIR-R04 · test_fr5_fr9_fifo_and_hold_boundary | Passed. A return started a three-day hold on the oldest reservation. Tested expiry yesterday, today and tomorrow, including the next member succeeding after expiration. |
| FR10 | let staff mark a pending fine paid with the payment date; a fine that is not pending cannot be paid or waived | test_fr10_fr11_fine_role_and_state · generated fine path tests | Passed. Authorized payment set the payment date. Paid and waived fines rejected authorized settlement without modifying their fields. |
| FR11 | let only an administrator waive a fine, and not let a member pay one | test_fr10_fr11_fine_role_and_state · generated fine path tests | Passed. Only admin could waive a pending fine. Member payment and librarian waiver were rejected and preserved the fine. |
| FR12 | let a member return their own loan but not another member's; staff may return any loan | CIR-R03 · test_return_decision_matrix · UC04-M/A2 | Passed. Tested owner, another member, librarian, and administrator across active, overdue and previously returned states using PostgreSQL. |
| FR13 | show only the signed-in user's own records on My loans, My reservations and My account | Sultan’s Playwright FR13 cases · team DEF-003 | Failed for a librarian on all three pages (DEF-003). The ordinary member saw only their own records on all three. |

Sultan’s evidence: [API run](evidence/acceptance/api/pytest.txt), [live HTTP and PostgreSQL readback](evidence/acceptance/api/live-http.json), [browser report](evidence/acceptance/browser/playwright-report/index.html), [redirect fix retest](evidence/acceptance/redirect-fix/playwright-report/index.html). Team references: [FR12 route tests](https://github.com/roshi12/library-manager/blob/12ba4c5ce066612abd3ade54384f1845796b35f9/tests/team/test_return_access.py), [FR13 results](https://github.com/roshi12/library-manager/issues/3#issuecomment-7255260200).

Replay, recovery, and performance remain traceable through CIR-B04, CIR-X01, and CIR-X02. The draft assigns no dedicated FR ID to those criteria.

## Business rule references verified in team use cases

These are the repository’s **BR** labels. They provide a cross-reference independent of the FR numbering.

| Team rule | Sultan’s circulation evidence |
| --- | --- |
| BR1 · Maximum five active loans | CIR-B02, `test_active_loan_boundary`, UC03-E2 |
| BR2 · Active account and unexpired membership | CIR-B02, expiry-day cases and deactivation API checks |
| BR4 · Late return incurs 0.50 per day | CIR-R02, `test_return_fine_boundary`, UC04-A1 |
| BR5 · First member in reservation queue has priority | CIR-B03, `test_borrow_business_rules` owner and foreign queue cases |
| BR6 · New borrow marks a copy on loan and sets a 14-day due date | CIR-B01, `test_generated_book_input` asserts the due-date interval, on-loan state and persistence. |
| BR7 · One successful return per loan | CIR-R03, repeat-return API cases, UC04-E1 |
| BR8 · Queue head gets a three-day hold after return | CIR-R04, the FIFO and hold-boundary cases check priority before, on, and after expiry. |

Sultan’s PostgreSQL fine decision table covers BR3 (pending fine eligibility for payment or waiver) and BR9 (staff payment and admin-only waiver). Roshan’s UC02 gives complementary browser coverage.

Team sources: [UC01 borrow](https://github.com/roshi12/library-manager/blob/12ba4c5ce066612abd3ade54384f1845796b35f9/tests/team/e2e/UC01-borrow-a-book.md), [UC02 return and fine](https://github.com/roshi12/library-manager/blob/12ba4c5ce066612abd3ade54384f1845796b35f9/tests/team/e2e/UC02-process-a-return.md).

## Shared defect reference

Sultan’s LM-SQ-05 and the team’s [DEF-005](https://github.com/roshi12/library-manager/issues/6) describe the same guest-login redirect. The failure in [Sultan’s browser evidence](evidence/acceptance/browser/playwright-report/index.html) is a baseline observation. The proposed change is on [pull request #7](https://github.com/roshi12/library-manager/pull/7). The targeted UC03-A1 retest passed against the fix frontend. The baseline failure remains in the acceptance report.
