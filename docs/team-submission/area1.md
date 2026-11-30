# Area 1 static analysis white-box tests mutation and CI

Abdula (Muhammad Abdullah Roshaan) owns Area 1. The results in this section are dated 29 November 2026 and were recorded in the team's Library Manager SQE Project Log. The baseline source is `ed5a427805e9fc9e6398b0b2329416c046060f83` (tag `baseline`). The local white-box and mutation results below identify their own test revisions. They are historical measurements on those revisions. The test counts and the SonarQube scan must stay attached to those configurations when comparing them with later circulation changes.

## Static analysis and complexity

The team log records a SonarQube Community Build `26.11.0.134175` analysis at approximately 10:41 on 29 November. Figure 70 records SonarScanner CLI `8.5.0.16571` from the team's subsequent local version check. The analysis covered `app/` and `frontend/src/` and used baseline application source plus scanner settings. The local service was `http://localhost:9000`; the observations below and the preserved screenshots are the portable evidence.

| Metric | Observed | Interpretation |
| --- | --- | --- |
| Lines of code | 7,260 (Python 3,401; TypeScript 3,841; CSS 18) | Denominator for the team's defect-density calculation |
| Reliability | One Blocker finding, software-quality rating E | Middleware ordering requires review. The class rating reflects the worst issue. |
| Security | One Medium finding, software-quality rating C | The demo account password is hard-coded. Risk depends on where demo seeding is enabled. |
| Maintainability | One issue, software-quality rating A; 5 min technical debt | The middleware issue also affects maintainability. The log reports two unique findings overall. |
| Coverage | 0.0% of 2,444 coverable lines | The baseline scanner did not import a test report. The separate pytest coverage measurement appears below. |
| Duplication | 0.7% (63 duplicated lines out of 8,697 lines) | Little copied source at this granularity |
| Security hotspots | Zero | No hotspot was flagged for manual review by this analysis. |
| Cyclomatic complexity | 1,103 overall (backend 453; frontend 650) | Service files total 184, of which `loan_service.py` accounts for 38. |
| Default quality gate | Passed | The default gate on new code passed even though the overall-code view included the existing issues and absent imported coverage. |

The dashboard and measures are from the project log. The dashboard uses current software-quality ratings. The project's older API reliability rating was A on the same scan, so compare the same metric family across builds. [Figure 4, baseline dashboard](evidence/area1/area1-fig-04-sonarqube-baseline.png) · [Figure 5, Blocker issue](evidence/area1/area1-fig-05-sonarqube-blocker.png) · [Figure 70, scanner version](evidence/area1/area1-fig-70-sonarscanner-version.png)

**Hand calculation for `LoanService.borrow`.** In one connected control-flow graph the formula is V(G) = E − N + 2. Count an `if` once in the simpler graph: 32 edges, 25 nodes, V(G) = 9 (eight decisions plus one). Splitting the two queue-related `and` conditions yields 36 edges, 27 nodes, V(G) = 11 (ten decisions plus one). The graphs use a common exception exit and treat `_ensure_membership_active` as a call, since its internal decisions belong to a separate function. A nonempty queue can pass the earlier ownership check only when its first reservation is the current member's. The later branch for a nonempty queue owned by someone else is consequently infeasible, leaving ten feasible basis paths. The SonarQube file view measured 38 for all of `loan_service.py`. The team's script counted 39 for that file and 11 for borrow. Excluding the generator expression in renewal reconciles the file counts, but the explanation remains an inference. The team did not capture a direct function-level SonarQube metric. [Figure 8, per-if CFG](evidence/area1/area1-fig-08-borrow-cfg-single.png) · [Figure 9, split CFG](evidence/area1/area1-fig-09-borrow-cfg-split.png) · [Figure 59, circulation code map](evidence/area1/area1-fig-59-circulation-code-map.png)

## White-box coverage and feasible MCC

The team suite under `tests/team/` is separate from the upstream suite. Historically, 154 team tests passed in 10.81 seconds after `4324393`. The measured `app/services` scope had 577 statements and 158 branches, zero missed statements and zero partial branches (100% statement and branch coverage). The measure excludes API routes and repositories. The later 166-test local run included the mutation-gap cases. The later FR12 route test commit `12ba4c5` brought the then-current team suite to 170 passing tests. The project log gives those as separate runs. [Figure 28, service coverage](evidence/area1/area1-fig-28-service-coverage.png) · [Figure 62, FR12 team tests](evidence/area1/area1-fig-62-fr12-team-tests.png)

The critical module is the historical `loan_service.py`. “NE” means the right-hand operand has no feasible value when the guard short-circuits. This is distinct from an independently defined value that the program does not evaluate. D1 uses both possible return-date values even when Python skips the right operand. Row numbers restart for each decision. [Figure 24, 36 passing tests after adding the fourth D1 case](evidence/area1/area1-fig-24-mcc-team-tests.png)

| Decision, conditions A and B | Row | A | B | Outcome | Historical team test |
| --- | --- | --- | --- | --- | --- |
| D1 second return: status RETURNED OR existing return date | 1 | F | F | Accept | test_return_in_time_creates_no_fine |
| D1 | 2 | F | T | Refuse | test_a_loan_cannot_be_returned_twice[return_date_is_set] |
| D1 | 3 | T | F, short-circuited | Refuse | test_a_loan_cannot_be_returned_twice[status_is_returned] |
| D1 | 4 | T | T, short-circuited | Refuse | test_a_loan_cannot_be_returned_twice[both] |
| D2 expired membership: expiry exists AND date is before today | 1 | F | NE | Accept | test_p08_nobody_waiting_and_loan_is_created |
| D2 | 2 | T | F | Accept | test_membership_that_expires_today_is_still_accepted |
| D2 | 3 | T | T | Refuse | test_membership_that_expired_yesterday_is_refused |
| D3 reserved title: queue nonempty AND head belongs to another member | 1 | F | NE | Continue | test_p08_nobody_waiting_and_loan_is_created |
| D3 | 2 | T | F | Continue | test_p09_member_first_in_queue_borrows_and_reservation_is_fulfilled |
| D3 | 3 | T | T | Refuse | test_p06_book_is_reserved_for_another_member |
| D4 fulfill reservation: queue nonempty AND head belongs to this member | 1 | F | NE | No fulfillment | test_p08_nobody_waiting_and_loan_is_created |
| D4 | 2 | T | F | Infeasible at this point | D3 already rejected the other-member queue head |
| D4 | 3 | T | T | Fulfill | test_p09_member_first_in_queue_borrows_and_reservation_is_fulfilled |
| D5 start next hold: queue nonempty AND head has no hold date | 1 | F | NE | No hold | test_return_in_time_creates_no_fine |
| D5 | 2 | T | F | Preserve hold | test_return_does_not_restart_a_hold_that_has_a_date |
| D5 | 3 | T | T | Start a three-day hold | test_return_starts_the_hold_for_the_first_person_waiting |

All 15 feasible MCC rows were covered in the historical results. The MC/DC pairs for D1 are A 1/3 and B 1/2. For D2, D3, and D5 the pairs are A 1/3 (short-circuit or masking form) and B 2/3. D4 shows A 1/3 in the same form. B cannot be false when evaluated at D4, so an independent B effect cannot be demonstrated. This limitation is consistent with equivalent mutations S10 and S12. Single-condition decisions are supported by branch coverage. [Borrow basis-path tests](https://github.com/roshi12/library-manager/blob/4324393/tests/team/test_borrow_paths.py) · [Return and renewal tests](https://github.com/roshi12/library-manager/blob/4324393/tests/team/test_loan_return_renew.py) · [Fine and reservation tests](https://github.com/roshi12/library-manager/blob/4324393/tests/team/test_fines_reservations.py)

## Mutation strength

Cosmic Ray `8.9.0` targeted the loan, reservation and fine services. On each run 514 mutants were generated. The prefilter removed 132 type-hint-only mutations and 60 invalid-Python mutations. The score denominator is 322 executable mutants. The three business-rule-specific operators were `remove-raise` (26 rule rejections), `skip-status-change` (10 state changes), and `skip-commit` (9 persistence points). Each operator killed every one of its mutants on both runs.

| Run | Killed | Survived | Score | Team source |
| --- | --- | --- | --- | --- |
| First | 288 | 34 | 89.44% | d83a25c and log Figure 35 |
| After 12 added cases | 303 | 19 | 94.10% | bd573f2 and log Figure 38 |

The analysis classifies all 34 first-run survivors. The 15 killable test gaps were S06–S09, S11, S13, S21–S27, S30 and S34. They covered queue-head order and fulfillment, comparison and identity with large IDs, values above the renewal cap, missing membership flags, future expiry, hold-preservation and instance invocation. The 19 historically equivalent survivors were S01–S05, S10, S12, S14–S20, S28–S29, and S31–S33. Their equivalence uses the existing call signatures, enum values and reachable states of the tested revision. The second run killed all 15 gaps and left the 19 classified equivalents. [Full 34-row analysis with verdict and action for each mutant](https://github.com/roshi12/library-manager/blob/bd573f2/tests/mutation/survivor-analysis.md) · [Raw summary](https://github.com/roshi12/library-manager/blob/bd573f2/tests/mutation/results/summary.txt) · [Figure 35, first run](evidence/area1/area1-fig-35-mutation-first.png) · [Figure 38, second run](evidence/area1/area1-fig-38-mutation-second.png)

## CI verification and release limitation

The historical team workflow in `.github/workflows/quality-gates.yml` at `df9d9c8` runs on pull requests and separates service coverage, Cosmic Ray and SonarQube. Its documented minimums are 100% service statement and branch coverage, mutation score 94.00%, SonarQube service coverage 100%, at most one Blocker, security rating C or better, maintainability rating A and duplication at most 3%. The mutation gate also fails if mutants cannot run. The upstream workflow separately builds and tests the repository. The planned browser CI job appears on the redirect-fix branch. [Gate configuration](https://github.com/roshi12/library-manager/blob/df9d9c8/.github/workflows/quality-gates.yml) · [Threshold rationale](https://github.com/roshi12/library-manager/blob/df9d9c8/docs/quality-gates.md)

The documented change in DEF-005 failed in UC01-A1 on the pre-fix frontend and passed in the local fix run. The team log records six passes plus that one failure before the fix, and 14 local passes for the then-existing UC01 and UC02 cases on the fix branch. After a UC02 case was added elsewhere, the log recorded 14 passes and one redirect failure on team-setup. These are separate runs. [Fix PR #7](https://github.com/roshi12/library-manager/pull/7) · [Figure 43, pre-fix](evidence/area1/area1-fig-43-redirect-baseline-tests.png) · [Figure 52, local fix](evidence/area1/area1-fig-52-redirect-fix-tests.png) · [Figure 68, later team-setup browser run](evidence/area1/area1-fig-68-team-browser-results.png)

GitHub Actions check annotations for PR #5 and PR #7 record that the account billing lock prevented jobs from starting. The branches had no protection reported by GitHub at review. An executed successful fix gate, a deliberately rejected PR whose jobs actually ran, and enforced required checks remain unverified. Keep CI open and hold merge and deployment until the jobs run and their outcomes can be demonstrated. [Team PR #5](https://github.com/roshi12/library-manager/pull/5) · [PR #5 check run](https://github.com/roshi12/library-manager/actions/runs/46256330190) · [PR #7 check run](https://github.com/roshi12/library-manager/actions/runs/46252816023) · [Figure 42, jobs not started](evidence/area1/area1-fig-42-ci-billing-lock.png)

## Historical defect and monitoring evidence

The team's 29 November five-issue register comprises [DEF-001 / issue #1](https://github.com/roshi12/library-manager/issues/1) (CORS ordering, Low/P3, Fix), [DEF-002 / issue #2](https://github.com/roshi12/library-manager/issues/2) (hard-coded demo password, Medium/P2, move to configuration), [DEF-003 / issue #3](https://github.com/roshi12/library-manager/issues/3) (librarian personal pages, Medium/P2, Fix), [DEF-004 / issue #4](https://github.com/roshi12/library-manager/issues/4) (returned loan still has due-date countdown, Low/P3, Fix), and [DEF-005 / issue #6](https://github.com/roshi12/library-manager/issues/6) (login redirects away from the book, Medium/P2, Fix through PR #7). The statuses in the log were open, and the redirect repair passed locally. Match risk IDs to the final unified risk register and keep this historical five-issue denominator distinct from subsequently reported circulation defects.

**DEF-005 five whys.** The screen showed the catalogue. The signed-in redirect selected it. The form also navigated to the book, creating two competing destinations (the timing is inferred). Only the form read the saved origin. The original frontend pipeline only linted and built, so no end-to-end regression exercised redirect-back. The fix shares the target. Prevention is to run the use-case job on every PR and extend the redirect checks. [Figure 54, original fishbone](evidence/area1/area1-fig-54-fishbone-redirect.png)

**DEF-003 five whys.** Personal pages rendered all results. Calls did not give the signed-in member ID. The service scopes member accounts but allows staff all results. The page relied on the shared list without imposing a personal filter. There was no staff-login browser regression in the original repository. Corrective action is explicit signed-in-user filtering on loans, reservations and fines. Preventive action is the three FR13 cases that prove own results are present and others' are absent. The historical FR13 checks reproduced the issue on all three pages. [Figure 55, original fishbone](evidence/area1/area1-fig-55-fishbone-personal-pages.png) · [FR13 evidence in issue #3](https://github.com/roshi12/library-manager/issues/3#issuecomment-7255260200)

For the same five historical issues, the Pareto categories were functional 2/5 (40%), security 1/5 (20%), configuration 1/5 (20%) and UI 1/5 (20%), with cumulative percentages of 40, 60, 80 and 100. The historical monitoring record reports five defects across 7.260 KLOC (0.69 defects/KLOC), 11 of 13 draft requirements with at least one passing test, and a reopen rate not calculable with zero closed issues. The control action was to continue local verification while the billing lock blocked CI. These figures describe the earlier evidence, rather than a new combined release run. [Figure 56, original Pareto chart](evidence/area1/area1-fig-56-defect-pareto.png)

The [original image manifest](evidence/area1/original-image-manifest.csv) records captions as printed in the project log, DOCX media paths and SHA-256 hashes of the unmodified evidence bytes. The diagrams are team project-log figures and the tool screenshots remain tied to their recorded runs. The project log attributes test drafting, the code map and diagrams to Claude assistance, and records student actions for specific runs/commits. Any final AI-use attestations and personal review should use that actual record.
