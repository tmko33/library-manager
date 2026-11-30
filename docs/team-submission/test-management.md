## Test management

The test basis uses the two circulation workflows in the Library Manager project log. Borrow writes the loan and physical-copy records. Return reads and updates those records, starts the reservation hold where applicable, and creates a late fine that staff can settle. FR1–FR13 remain the identifiers for evidence and team approval. The upstream MIT baseline is Git tag `baseline`, commit `ed5a427805e9fc9e6398b0b2329416c046060f83`.

### Plan and ownership

| Workstream | Owner | Coverage and handoff |
| --- | --- | --- |
| Static analysis, white box, mutation and CI | Abdula / Muhammad Abdullah Roshaan | SonarQube metrics and CFG, business-rule tests, Cosmic Ray evidence, gates, UC01 and UC02 |
| API, data generation, performance and recovery | Sultan Shah | Circulation API and PostgreSQL integration, generated EP/BVA, live readback, k6, controlled recovery, UC03 and UC04 |
| Usability, accessibility and defensive security | Maham | UC05 and UC06, keyboard and validation checks, accessibility analyses, Playwright role decisions, passive ZAP and dependency auditing |
| Test management, integrations and hand-in | Shared | Each member validates their own results. The team agrees requirements and release targets and verifies the submission and viva evidence. |

The entry criteria are a pinned commit, a successful migration and synthetic seed, and a passing application readiness check. Reproduce in a dedicated PostgreSQL instance and Chromium. Before each suite, start from its specified clean database or named fixture. Suspend if fixture reset fails, output cannot be attributed to a commit, the runtime becomes unavailable, or a destructive test targets a shared database. Resume after isolating that cause and repeating the setup and smoke checks. For high risks, use generated boundaries, decision/state tests, database readbacks, and executable failure/recovery cases as applicable. For medium risks, cover representative success and rejection with records checked. For lower risks, use a targeted check or source review, with the limitation recorded.

The recorded work took place on 29 November. Roshan first reported the local baseline and defect triage. Sultan recorded API, browser, recovery and performance evidence that day, and the integrated report was reconciled afterward. No weekly result is inferred for an unsupplied period.

### Effort

| Area | Work items and O / M / P hours | PERT hours | Actual human effort |
| --- | --- | --- | --- |
| Abdula | Sonar and CFG 4 / 6 / 9; white box 7 / 10 / 15; mutation and CI 5 / 8 / 12; use cases and viva 6 / 8 / 12 | 33.0 | Awaiting member’s recorded hours |
| Sultan | Endpoints and API 7 / 10 / 15; generator 5 / 8 / 12; performance/recovery 4 / 6 / 9; use cases and viva 6 / 8 / 12 | 33.0 | Awaiting member’s recorded hours |
| Maham | Browser/accessibility 7 / 10 / 15; security 5 / 8 / 12; reproducibility and integration 4 / 6 / 9; use cases and viva 6 / 8 / 12 | 33.0 | Awaiting member’s recorded hours |

PERT uses (optimistic + 4 × most likely + pessimistic) ÷ 6. Tool runtime is recorded with the respective runner. Individual variances require the members’ actual effort records.

### Risk register

Likelihood and impact each use 1–5. A score of 16–25 is high, 9–15 medium, and 1–8 low. Existing Sultan identifiers are retained so prior defect evidence remains traceable.

| ID | Risk | L × I | Control and residual decision |
| --- | --- | --- | --- |
| R-CIR-01 | Loan, fine or physical-copy records disagree | 3 × 5 = 15 | PostgreSQL and HTTP readback; recheck on a changed build |
| R-CIR-02 | A persisted overdue loan does not block a new borrow | 4 × 5 = 20 | Active and flagged-overdue state cases; require the release regression and gated execution |
| R-CIR-03 | Retrying borrow creates another loan or consumes an extra copy | 4 × 5 = 20 | Sequential and concurrent replay, remaining availability and reborrow after return; record results for the exact build |
| R-CIR-04 | A member can act on another member’s circulation record | 3 × 5 = 15 | Role and state API matrix plus normal Playwright requests and unchanged data after denial |
| R-CIR-05 | A failed write leaves a half-applied loan or fine | 3 × 5 = 15 | Inject failure after flush and before commit for borrow and late return; verify retry once |
| R-CIR-06 | Authenticated loan-detail lookup exceeds its response budget | 3 × 4 = 12 | Timed 1- and 5-user k6 runs; historical measurements cease to establish a newer build’s result |
| R-CIR-07 | Published API errors differ from actual responses | 3 × 3 = 9 | OpenAPI media type and schema check against the same routes |
| R-CIR-08 | Sign-in returns a guest to the wrong screen | 3 × 3 = 9 | UC03-A1 on baseline and the fix; preserve each run |
| R-CIR-09 | Librarian sees other users’ records on personal pages | 4 × 5 = 20 | FR13 on all three pages; verify staff panel still operates as intended |
| R-CIR-10 | Keyboard or document accessibility obstructs circulation | 3 × 4 = 12 | Keyboard and validation flows, axe and Lighthouse evidence, comparison after remediation |
| J1 | Hosted CI or protection prevents demonstrating the quality gate | 5 × 4 = 20 | GitHub billing and branch checks are external blockers; maintain a hold |
| J2 | Another machine cannot reproduce the reported build or reset | 4 × 4 = 16 | Commit references, tool versions, startup commands, raw reports, and Git history in the archive |

| Likelihood / Impact | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| 5 |  |  |  | J1 |  |
| 4 |  |  |  | J2 | R-CIR-02, 03, 09 |
| 3 |  |  | R-CIR-07, 08 | R-CIR-06, 10 | R-CIR-01, 04, 05 |
| 2 |  |  |  |  |  |
| 1 |  |  |  |  |  |

### Measurable exit conditions

1. Both major borrowing regressions pass against the candidate. Flagged-overdue borrowing is rejected with no stored loan, and an identical same-member checkout with another copy available leaves exactly one loan. Scope risks R-CIR-02/R-CIR-03.
2. Playwright exercises at least four access decisions across two roles and both workflows, including allowed and denied actions. Zero checks grant access they should deny. FR13 exposes zero foreign records on the three librarian personal pages. Scope risks R-CIR-04/R-CIR-09.
3. Authenticated loan detail p95 stays at or below 500 ms with fewer than 1% unexpected failures in each of four 65-second runs. Scope risk R-CIR-06.

### Progress and GQM

| Period | Plan and observed work | Control action | GQM interpretation |
| --- | --- | --- | --- |
| Week ending 29 November, baseline | Pin scope and complete Area 1 and Sultan’s evidence. The project log lists team tests, local mutation and browser results. Sultan’s baseline acceptance maps all 13 draft requirements, with three failing at baseline. | Preserve baseline outputs and isolate the redirect retest; record the overdue and duplicate-loan risks. | Baseline requirement pass rate is 10/13 in Sultan’s mapped acceptance. The team project log records a different earlier coverage snapshot; retain its own denominator and build. |
| 30 November, candidate review | Reconcile the draft report with observed API, browser and nonfunctional evidence. Run the candidate and audit packaging. | Execute the originally failing regressions, record final availability of evidence without converting planned results into passes, and keep GitHub CI blockers open. | The team log’s defect-density calculation is 5/7.260 KLOC, about 0.69 confirmed findings per KLOC at its recorded snapshot. No verified closed-defect denominator is supplied for a reopen rate. |

No later-week reports are claimed. At formal submission, record actual effort and any subsequent defect reopen or closure with its issue or commit link.
