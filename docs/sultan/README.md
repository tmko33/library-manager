# Sultan’s circulation test handoff

Workstream owner: Sultan. UC03 covers borrowing and UC04 covers returning in Library Manager.

Application baseline: `df9d9c8968cf75e0993b64ce5c09a143d12380a3` on the team’s `team-setup` branch. The production routes were exercised against local PostgreSQL with synthetic accounts and records. Sultan’s additions live in this folder and `tests/team/sultan/`.

## Reproduce the API and recovery tests

From the repository root, use Python 3.12, a dedicated PostgreSQL development database and a separate disposable test database. The upstream pytest fixture recreates tables in `TEST_DATABASE_URL`; use a database created just for this suite. Use `evidence/api/python-packages.txt` for the tested package versions.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r docs/sultan/evidence/api/python-packages.txt
pip install --no-deps -e .
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:55439/library
export TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@127.0.0.1:55439/library_test
python -m tests.team.sultan.export_spec
python -m tests.team.sultan.generate tests/team/sultan/openapi-baseline.json tests/team/sultan/cases-baseline.json
python -m tests.team.sultan.generate tests/team/sultan/openapi-changed.json tests/team/sultan/cases-changed.json
pytest -ra tests/team/sultan --junitxml=docs/sultan/evidence/api/junit.xml
```

For an additional normal HTTP check, start the backend as described below and run `python -m tests.team.sultan.live_http` against the local development database. The probe seeds its own book and member, then records request IDs and persistent readback. The [review run](evidence/review/api/live-http.json) includes a separate PostgreSQL readback of the persisted copy, loan and fine rows.

The preserved baseline and demonstration contracts share the HTTP input schema. The demonstration changes the active-loan cutoff from 5 to 3 and the minimum membership time remaining from 0 to 2 days. Regeneration changes three-point values from 4/5/6 to 2/3/4 and from −1/0/1 to 1/2/3 respectively. The demonstration checks generator behavior. The repository application still runs the baseline rules.

## Reproduce the browser flows

Run `alembic upgrade head` on a fresh synthetic development database. Then run:

```sh
python -m tests.team.sultan.seed_browser > docs/sultan/evidence/browser/fixture.json
uvicorn app.main:app --host 127.0.0.1 --port 18039
```

In a separate terminal, start the frontend:

```sh
cd frontend
npm ci
VITE_PROXY_TARGET=http://127.0.0.1:18039 npm run dev -- --host 127.0.0.1 --port 15139 --strictPort
```

Use Node 22, Playwright 1.53 or newer and Chrome/Chromium. Put the matching Playwright package on `NODE_PATH` or install it in a local test tooling directory and put that directory’s `node_modules` on `NODE_PATH`. Use `CHROME_BIN` to override the browser path.

```sh
node "$NODE_PATH/playwright/cli.js" test -c tests/team/sultan/browser/playwright.config.cjs
```

The single-worker browser suite changes records. Use a new, freshly migrated synthetic database and regenerate the fixture before each complete rerun. Keep the same fixture within a run. The PNGs are original `page.screenshot` output. The exception flow for a network error deliberately aborts one request in Playwright; the separate API recovery test flushes real database writes and fails before commit.

## Reproduce load measurement

Use the same synthetic database and its dedicated `perf` account and loan. Read the thresholds and pacing in [the performance protocol](performance-protocol.md) before starting. Run one trial at a time and keep other application test suites idle.

```sh
loan_id=$(python -c 'import json; print(json.load(open("docs/sultan/evidence/browser/fixture.json"))["perf"]["loan"])')
for vus in 1 5; do
  for trial in 1 2; do
    VUS="$vus" LOAN_ID="$loan_id" k6 run --quiet tests/team/sultan/read-loan.k6.js \
      > "docs/sultan/evidence/performance/vus-$vus-trial-$trial.json"
  done
done
python -m tests.team.sultan.summarize_k6 docs/sultan/evidence/performance
```

## AI-use record for Sultan to verify

Codex helped guide the assignment by interpreting the brief, mapping the circulation workflows, and suggesting coverage and test design. It also generated and edited test code and report material, executed the local test tools, and captured reports and screenshots from those runs. The handoff preserves the prompts and raw evidence. Sultan’s personal verification is pending. Codex prepared the local commits at Sultan’s request. After personal review, Sultan records the commands and results he personally verified and any changes he made.

## Final acceptance results

- [API run](evidence/acceptance/api/pytest.txt) and [JUnit](evidence/acceptance/api/junit.xml). The expanded run passed 154 cases and reproduced two known defects. It covered 14-day due dates, deactivation, FIFO and expiry, queue enrollment, pending late fines, fine settlement roles and states, and administrator returns.
- [Live HTTP record](evidence/acceptance/api/live-http.json). Eleven response request IDs and direct PostgreSQL verification. The borrow and return fault-injection checks are recorded in the API run.
- [Baseline browser report](evidence/acceptance/browser/playwright-report/index.html). Twelve passed and four failed. The guest redirect failed once, and librarian records were visible on all three FR13 pages. [Separate redirect retest](evidence/acceptance/redirect-fix/playwright-report/index.html) passed on the team’s fix frontend.
- [k6 comparison](evidence/performance/comparison.csv). The last four baseline trials passed with p95 15.852–19.798 ms and zero unexpected failures. The workload and tested backend were unchanged by the acceptance-suite changes.
- Recommendation for circulation: hold. [Draft acceptance handoff](draft-acceptance.md) · [Requirements crosswalk](requirements-crosswalk.md) · [Release criteria](release-criteria.md)

## Team handoff

Use [Sultan’s completion handoff](completion.md) and the [two major defect analyses](defect-analysis.md) in the shared report. The analyses include five whys, fishbones, source and run evidence, corrective actions, and retest criteria. [Traceability](traceability.csv) links the draft team wording to Sultan’s executed cases.
