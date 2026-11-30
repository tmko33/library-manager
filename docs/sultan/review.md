# Review of Sultan’s Library Manager workstream

**Scope and attribution.** UC03 is borrowing and UC04 is returning. Reviewed the circulation test code, OpenAPI inputs, integration checks, reports and evidence on the team baseline `df9d9c8968cf75e0993b64ce5c09a143d12380a3`. Codex performed this separate review and verification pass and created the local commits at Sultan’s request. Sultan owns the workstream and still needs to perform his personal verification for the course.

## Corrections from review

- The k6 response check now counts an invalid JSON response as an unexpected failure. All four performance trials were rerun after the change. Both sets of raw results and the original workload are preserved.
- Standalone seed and smoke commands require a loopback PostgreSQL address. They create only synthetic fixtures. The live check verifies the copy, loan and fine rows directly through a fresh PostgreSQL session after verifying the HTTP responses.
- Added independent checks for two concurrent requests for one copy and for rollback and retry of a late return after PostgreSQL flushes the fine. Original screenshots, runner output and exports are covered by the evidence manifest and Git line-ending protection.

## Verification

| Area | Earlier review result |
| --- | --- |
| API and integration | 70 cases, with 68 passes and two documented expected failures. The one-copy race persisted exactly one loan. |
| Live HTTP and database | 11 response request IDs. The same loan changed from active to returned and availability went 1 → 0 → 1. A fresh PostgreSQL session found exactly one returned loan for the available copy and no fine. |
| Recovery | Borrow and late return both rolled back after a controlled post-flush, pre-commit failure. Retrying persisted the intended record. Repeating either successful request in its test fixture caused no extra record. |
| Performance | Four 65-second trials at one and five virtual users. 7,038 completed reads. p95 15.852–19.798 ms and no unexpected failures. |
| Browser | 9 of 10 passed on a fresh database. The guest redirect reproduced. The failed case verified no loan or availability change. Ten original Playwright screenshots were saved from this run. |
| Evidence | Raw tool output, test reports, PNG captures and the SHA-256 manifest are in `evidence/`. |

The later full draft acceptance run is recorded in [draft acceptance](draft-acceptance.md).

## Remaining findings

LM-SQ-01 allows borrowing despite a persisted overdue loan. LM-SQ-02 permits a repeated borrow to create a second loan against another available copy. LM-SQ-05 redirects a signed-in guest to the catalogue during the borrow flow. The circulation recommendation is hold. The additional API coverage checklist mentioned in the class brief was unavailable among the supplied course files.
