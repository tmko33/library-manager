# Repeat the browser and passive checks

Run local test services only. Follow TEAM_README.md and the application’s own seed instructions. The browser tests assume synthetic demo librarian and staff accounts. The official browser baseline used the git commit noted in each evidence environment file. The playwright test commands produce the JSON and HTML reports automatically.

## Usability and accessibility

1. Prepare a fresh database with Alembic and `python -m tests.team.sultan.seed_browser > /tmp/library-browser-fixture.json`. Use the same DSN for the API and seed. Start the API on port 18046, or set SQE_ACCESS_API. Run Vite on port 15146 with VITE_PROXY_TARGET set to that API.
2. In `tests/team/submission_area3/accessibility`, run `npm ci`. Set SQE_ACCESS_FIXTURE to fixture JSON, SQE_ACCESS_OUTPUT to a writable evidence directory, and SQE_ACCESS_UI to the local frontend, then run `npm test`. CHROME_BIN defaults to /usr/bin/google-chrome.
3. With the same variables, run `SQE_ACCESS_PHASE=before npm run audit`. After preserving the original results, apply `docs/team-submission/evidence/accessibility/book-detail-contrast.patch` to an isolated checkout. Start that frontend with the same API and fixture, and run `SQE_ACCESS_PHASE=after SQE_ACCESS_SCREENS=book-detail npm run audit` using the new frontend URL.

## Security browser and passive scan

1. Use a disposable PostgreSQL container named sqe-area3-db (or set AREA3_DB_CONTAINER to another sqe-area3-* fixture container). Create the team_area3 database. Apply migrations and seed demo records for this DSN. The reservation expiry test dates fixtures in that database. Vite defaults to port 15148 for these tests and needs its proxy pointed to the same API.
2. Install frontend dependencies and the separate accessibility Playwright package. At the repository root set NODE_PATH to the absolute `tests/team/submission_area3/accessibility/node_modules` directory and run `node "$NODE_PATH/playwright/cli.js" test -c tests/team/submission_area3/security/playwright.config.cjs`. Set AREA3_BASE_URL and AREA3_EVIDENCE if needed. CHROME_BIN defaults to /usr/bin/google-chrome.
3. Start the local OWASP ZAP daemon with a loopback port. Set the local application as an in-scope context, enable scope-only passive analysis, and set AREA3_ZAP_PROXY to the loopback daemon before running the same Playwright command. Let the passive queue drain to zero and export alerts for just the development origin. Record the proxy message count and ZAP version.
4. Audit the frontend lockfile in frontend/ with `npm audit --json`. Audit the Python packages installed in the active app environment with pip-audit and save the package versions from that environment. Sanitise any token or credential values before publishing tool output.
