# Library Manager SQE team reproduction

The upstream starting point is tmko33/library-manager, MIT. The team fork is <https://github.com/roshi12/library-manager>. Git tag `baseline` points to `ed5a427805e9fc9e6398b0b2329416c046060f83`. Candidate runs are recorded separately from the historical baseline evidence. Use only a dedicated synthetic database for the project tests.

## Setup and reset

From a fresh clone, check out the commit for the evidence to reproduce. Use Python 3.12, Node 22+, a supported Chromium, and PostgreSQL as defined by the tracked configuration. On this team’s local builds use the pinned npm lockfiles.

```sh
git show --no-patch --oneline baseline
docker compose up -d db
python3.12 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --port 8000
```

In a separate terminal, run `npm ci` and `npm run dev` in `frontend/`. The Vite proxy sends UI API requests to the backend. Align the API URL and database DSN in any test configuration to the same local application. Git-tracked `tests/conftest.py` resets the configured `TEST_DATABASE_URL` per pytest case. Configure a separate disposable test database before invoking pytest. For browser reruns, create a new dedicated application database, apply migrations, and reseed the fixture specified by the suite. Never point the test reset at a shared or production DSN.

## Run matrix

- `pytest tests` covers upstream and team Python tests. `pytest tests/team` covers the team-owned suite. Record those denominators separately.
- `pytest tests/team --cov=app/services --cov-branch --cov-report=term` reproduces the service coverage checks. See `docs/quality-gates.md` for the hosted gate thresholds and `tests/mutation` for the Cosmic Ray commands and historic results.
- For UC01/UC02, use the Playwright package and configuration under `tests/team/e2e` and read the two use-case Markdown specifications.
- For UC03/UC04 and FR13, use the commands and synthetic seed JSON described in `docs/sultan/README.md`. The candidate seed and Playwright report are under `docs/team-submission/evidence/candidate/browser/`.
- The generated OpenAPI fixture baseline and two changed constraints, plus the generator, are under `tests/team/sultan/`. Regenerate from that checkout before running the API suite.
- For k6 and controlled recovery, use the script and protocols in `tests/team/sultan/` and `docs/sultan/`. Keep unrelated test loads idle during timed measurement.
- For Area 3, follow the local instructions included with the tests and evidence under `docs/team-submission/`.
- The GitHub Actions workflow files live under `.github/workflows/`. Hosted PR behavior and any external blockers are recorded as such in the team report.

Historical verified artifacts remain in `docs/sultan/evidence/`; other team results and candidate output are in `docs/team-submission/`. Every reported result must point to the corresponding run and stage.
