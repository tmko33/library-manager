# Sultan’s circulation completion handoff

**Scope.** Library Manager borrow and return on application baseline `df9d9c8968cf75e0993b64ce5c09a143d12380a3`. Sultan owns UC03 borrowing, UC04 returning, API and integration tests, generated OpenAPI data, performance, recovery, traceability, and proposed release criteria.

## Results for the team completion report

- **API and data integration.** 154 of 156 cases passed. Two reproduced known product defects and are recorded as expected failures. The live HTTP run traced 11 application response IDs and verified availability 1 → 0 → 1. An independent PostgreSQL query found one returned loan, one available copy, and zero fines. [API result](evidence/acceptance/api/pytest.txt) · [Live readback](evidence/acceptance/api/live-http.json)
- **Browser.** 12 of 16 tests passed on a freshly seeded database. UC03-A1 reproduced the guest redirect, and all three librarian FR13 cases failed while all member FR13 cases passed. The UC03-A1 retest passed on the team fix frontend. The acceptance runs captured seventeen original browser PNGs. [Playwright report](evidence/acceptance/browser/playwright-report/index.html)
- **Performance.** Four 65-second trials at one and five virtual users passed. Across 7,038 reads, trial p95 ranged from 15.852 to 19.798 ms and there were zero unexpected failures. [Comparison and raw traces](evidence/performance/)
- **Recovery.** Both controlled post-flush, pre-commit fault tests passed. Borrow rollback left no loan, and late-return rollback preserved the overdue loan and created no fine. The restored retries wrote the intended records once. [API result](evidence/acceptance/api/pytest.txt)
- **Release recommendation.** Hold circulation pending LM-SQ-01, LM-SQ-02 and FR13 repairs and baseline retest. FR1 passed only on the separate fix. Eligibility and duplicate prevention missed their targets. Read performance and recovery passed. [Release criteria](release-criteria.md) · [Root causes and risk links](defect-analysis.md)

## Shared-project integration

- Import the local traceability rows into the team matrix. The project log supplies all thirteen draft requirements. The crosswalk records Sultan’s observed results and now records Sultan’s API fine settlement evidence and his personal-page browser checks. [Traceability matrix](traceability.csv) · [Team crosswalk](requirements-crosswalk.md)
- Add the two open borrowing defects to the shared defect log and use their linked risks R-CIR-02 and R-CIR-03 in the team risk register. Retain the guest redirect as LM-SQ-05 under R-CIR-08. [Review record](review.md)
- The code and README disagree on renewal when only the borrower has queued a reservation. The pinned method rejects renewal for another member’s pending reservation. Renewal remains outside the project log’s drafted borrow and return workflows. Fine payment, waiver and personal pages are covered by FR10, FR11 and FR13 respectively.
- Personal verification, actual human effort, and the live viva are Sultan’s records to supply. The linked run durations are tool execution times. [Viva notes](viva.md) · [AI-use record](README.md#ai-use-record-for-sultan-to-verify)
