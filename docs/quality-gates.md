# CI quality gates

Two workflows run on every pull request and on every push to `master`.

| Workflow | Source | What it checks |
| --- | --- | --- |
| `.github/workflows/ci.yml` | Came with the original project, unchanged | Lint, formatting, types, **all tests** (original and team) with at least 85% coverage of `app`, Docker build, frontend lint and build |
| `.github/workflows/quality-gates.yml` | Added by the team | The three gates below |

## Thresholds

Values were measured on 29 November 2026.

| Gate | A pull request fails when | Measured | Why this limit |
| --- | --- | --- | --- |
| Team tests | Any test fails | 166 pass | A failing test means a documented rule is broken. |
| Coverage of `app/services` | Statement or branch coverage is below 100% | 100% (577 statements, 158 branches) | The project requires 100% for server-side business logic. New logic without a test is blocked. |
| Mutation score (loan, fine and reservation services) | Below 94.00%, or a mutant could not run | 94.10% (303 of 322) | The 19 survivors were analysed as equivalent. One more survivor among 322 gives 93.79% and fails. |
| SonarQube coverage | Below 100% on `app/services` | Not yet measured in CI | Same rule as above, checked by a second tool. |
| SonarQube Blocker issues | More than 1 | 1 (DEF-001) | The known defect is tolerated until it is fixed; a new Blocker is not. Lower to 0 with the fix. |
| SonarQube security rating | Worse than C | C (DEF-002) | Must not get worse than the baseline. |
| SonarQube maintainability rating | Worse than A | A | The baseline is A and should stay there. |
| SonarQube duplicated lines | Above 3% | 0.7% | 3% is the limit of SonarQube's default gate. |

## Limits of this setup

- GitHub cannot reach the SonarQube server on a student's computer, so the job
  starts a temporary server of the same version, creates the gate and discards it.
- A temporary server has no history, so the conditions apply to **overall code**,
  not only to new code.
- Mutation testing covers the three business rule services, not the whole backend.
- Coverage uses test doubles for the database; the routers and repositories are
  outside the 100% rule.
- If new code adds equivalent mutants, the survivors must be analysed before the
  mutation limit is changed.

## Blocking a merge

A failed check only blocks merging when the `master` branch is protected and the
checks are marked as required in the repository settings.
