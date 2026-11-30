# Circulation candidate results

The prior Sultan acceptance baseline is df9d9c8968cf75e0993b64ce5c09a143d12380a3. Keep it distinct from the original upstream baseline (ed5a427805e9fc9e6398b0b2329416c046060f83). Application candidate b380e47a3c4cf0598e3afb1a265b06b1d49f2177 includes Roshan’s redirect fix and the circulation and personal-page repairs. Candidate package changes after this source revision concern the test pipeline and evidence.

## API test generation and shared records

The committed OpenAPI exports and case files are in tests/team/sultan. Generate with `python -m tests.team.sultan.generate INPUT_SPEC.json OUTPUT_CASES.json`. The generated files are test inputs for pytest. IDs include below, at, and above 1 and valid or invalid partitions for absent, null, non-integer, string, boolean, selected persisted and missing records wherever the contract permits. Workflow rules supply business limits. The demonstration changes maximum active loans from 5 to 3 and minimum remaining membership validity from 0 to 2 days. The resulting BVA vectors move from 4/5/6 to 2/3/4 and from −1/0/1 to 1/2/3 respectively. Only the demonstration export uses these changed values.

The scoped HTTP paths cover borrow, loan detail/list, return, reservations, and fine detail and settlement. Expected status coverage includes 200, 201, 401, 403, 404, 409 and 422 plus two controlled 500 cases. Ordinary error responses use application/problem+json. Test a same-member retry with a second available copy, a two-member race on one available copy, repeat return, decision combinations by role and state, and unchanged records after rejection. Inputs without a declared upper bound are recorded as such. The scope excludes loan renewal, noncirculation CRUD, external deployments and production scale.

The live TCP API and independent PostgreSQL check passed on the candidate. One copy went from available to on loan to available, and the same loan became returned. Repeating the return produced loan_already_returned. PostgreSQL independently found one persisted returned loan for the copy, one available copy, and zero fines for the on-time return. The request IDs and readback are in evidence/candidate/api/live-http.json.

The candidate full suite reported 387 passed. Coverage of app/services was 579 statements and 160 branches, with zero missed or partial units. The run includes team and upstream tests, and the upstream cases are excluded from the team submission counts. The first candidate run reported 385 passes and two failures in upstream fixtures that intentionally borrowed multiple copies under one member. The inventory fixture was corrected to exhaust copies with two members. The limit fixture was corrected to use five distinct titles. These cases retain separate inventory and borrowing-cap assertions.

The 16-case Sultan Playwright run covered UC03 and UC04 (one main, two alternatives and two exceptions each) and six FR13 checks. All 16 passed, and the frontend built. The three staff personal pages showed only that account’s own loans, reservations and fines, while the staff workflow used the staff panel. Original browser images and the report are in evidence/candidate/browser.

## Controlled recovery

Two passing integration cases simulate a dependency failure after SQL flush and before commit. Borrow returns 500, saves no loan and leaves the copy available. On restoration, the retry produces one loan and marks one copy on loan. Late return returns 500, leaves the loan open and persists no fine. The restored retry returns the loan and saves exactly one pending fine. Assertions query PostgreSQL. The tests exercise controlled transaction rollback and restoration under local test conditions.

## Findings and triage

| Defect | Severity and priority | Cause, impact, candidate action and residual risk |
| --- | --- | --- |
| [LM-SQ-01](https://github.com/roshi12/library-manager/issues/8) | High / P1 | Overdue check matched only ACTIVE. Include outstanding OVERDUE and preserve due-date boundary. Candidate regression passed. R-CIR-02, hosted verification open. |
| [LM-SQ-02](https://github.com/roshi12/library-manager/issues/9) | High / P1 | A copy lock guarded only one copy, allowing a replay to use a different copy. Serialize same-member checkout and reject a duplicate open title, with reborrow allowed after return. Candidate regression passed. R-CIR-03, product rule and hosted verification open. |
| [LM-SQ-03](https://github.com/roshi12/library-manager/issues/10) | Medium / P2 | Invalid numeric member selection could fall through to the authenticated account. Distinguish explicit values from omission and verify unchanged records. R-CIR-04, hosted verification open. |
| [LM-SQ-04](https://github.com/roshi12/library-manager/issues/11) | Medium / P2 | OpenAPI metadata diverged from actual problem responses. Share problem metadata on scoped routes and assert the published schema. R-CIR-07, hosted verification open. |
| [DEF-003](https://github.com/roshi12/library-manager/issues/3) | Medium / P2 | Personal pages used staff-wide endpoints without personal filters. Scope each page by the signed-in member and scope its cache key. R-CIR-09, FR13 local retest passed. |
| [DEF-005](https://github.com/roshi12/library-manager/issues/6) | Medium / P2 | Login and the signed-in redirect chose different destinations. Reuse the saved origin. R-CIR-08, local reproduction and retest documented in PR #7. |
