# Browser usability accessibility and defensive security

Maham owns the workstream. The submitted browser and scan runs were executed with Codex assistance using local synthetic records. The Area 3 tests stay under tests/team/submission_area3. Personal verification by the area owner is pending.

## Use cases and usability

UC05 starts with an on-loan copy and a two-member pending queue. The first member cancels and reloads to find the persisted cancellation. The alternate cases cover canceling at the head and collecting as next member after return, and canceling the second entry with the first member retaining priority. The exception cases refuse a different member’s cancellation and a repeated cancellation without rewriting the record.

UC06 starts when staff return the only copy and activate a time-limited hold. The head collects the title and the reservation is fulfilled. Alternate cases cover staff expiring yesterday’s hold so the next member collects, and a hold that ends today with priority retained. Exception cases cover refusing a member outside the queue and denying a member’s attempt to run the staff expiry operation. Each flow checks the relevant persisted reservation and, when a book is collected, the loan.

The rerun reported 13/13 passes for 10 UC05 and UC06 browser flows plus three security-focused browser tests. An earlier run had 12 passes and one timeout during a test account switch. The harness now clears the previous browser session before signing in again. Evidence: security/playwright.txt, playwright-results.json, and playwright-report/index.html in the adjacent evidence folder.

The two separate usability scripts passed. Borrowing first showed “The member already has 5 active loans.” Returning one loan and retrying created a loan with a visible confirmation and verified persisted status. The login form was submitted using Enter. Focus traversed email, password and Entrar in that order. Returning the book displayed the confirmation, and readback found the loan returned and the copy available. The usability output and original screen captures are in evidence/accessibility.

## Accessibility baseline and comparison

| Screen | Lighthouse accessibility / best practices / SEO | axe findings and affected elements |
| --- | --- | --- |
| Catalogue | 93 / 100 / 91 | Contrast (18); heading order (1) |
| Login | 94 / 100 / 91 | Contrast (1) |
| Book detail | 93 / 100 / 91 | Contrast (1) |
| Member loans | 95 / 100 / 91 | Contrast (1) |
| Member reservations | 100 / 100 / 91 | Zero |
| Member account | 100 / 100 / 91 | Zero |
| Staff loans | 95 / 100 / 91 | Contrast (20); nonunique landmark (1) |
| Staff fines | 95 / 100 / 91 | Contrast (2); nonunique landmark (1) |

Lighthouse and axe overlap is counted once per affected rule and element. Full JSON retains selectors and audit detail. The first six screens include both anonymous and authenticated states, and the two staff screens were measured authenticated. Lighthouse 13.0.1 and axe through @axe-core/playwright 4.11.1 ran under Chromium. The preserved baseline was 199ea19. The same book detail screen was rerun with the one-line patch in an isolated checkout. Accessibility rose from 93 to 100, the one axe contrast violation became zero, and best practices and SEO remained 100 and 91. The PDF includes original before and after screenshots. See evidence/accessibility for both JSON sets and tool versions.

| Finding | Severity / risk | Cause, user effect and disposition |
| --- | --- | --- |
| Pale text such as the book classification label and staff table metadata | Serious / R-CIR-10 | Light gray on white measured 2.63:1 on book detail against 4.5:1 required by the axe rule. Users with limited contrast sensitivity may miss metadata. The isolated book patch darkened the label and passed. Apply the validated change and review other affected surfaces. |
| Catalogue heading order | Moderate / R-CIR-10 | Catalogue structure skips a heading level. Screen reader heading navigation can miss the intended information hierarchy. Use successive heading levels based on document structure. |
| Staff landmark uniqueness | Moderate / R-CIR-10 | Staff layouts expose landmarks without distinct accessible names. This makes landmark navigation ambiguous. Keep a single main landmark and name repeated navigation regions. |
| Missing meta description on measured views | Low / R-CIR-10 | A shared client document lacks descriptive metadata, which affects public catalogue previews. Add a description for indexable pages and decide a crawl policy for personal and staff views. |

## Defensive controls and observations

The main surfaces are catalogue availability and authenticated loan, return, reservation, and fine endpoints. Inputs include role, current membership, record identifiers and lifecycle state. Enforce identity from the authenticated account, check loan and reservation ownership, apply staff/admin policy server-side, and validate record state before modifying shared data.

| Browser check | Expected | Observed |
| --- | --- | --- |
| SEC-01 member checkout for self | Allow | 201 and one saved loan for the member |
| SEC-02 member checkout for another member | Deny | 403; no loan and no inventory change |
| SEC-03 unrelated member return | Deny | 403 and the loan remained open |
| SEC-03 librarian return | Allow | 200 and the loan was returned |
| SEC-04 member cancellation of own pending reservation | Allow | 200; reload and service readback confirmed cancellation |
| SEC-05 member cancellation of another member’s reservation | Deny | 403 and unchanged reservation |
| SEC-06 librarian runs hold expiry | Allow | 200; dated hold expired and next member could collect |
| SEC-07 member runs hold expiry | Deny | 403 and unchanged hold |

ZAP 2.17.1 passively inspected the loopback development proxy while the browser test ran the borrow and return actions and queue flows. Its passive queue drained to zero. The proxy counted 1,873 messages. Exported alerts are sanitised to omit potentially sensitive evidence and query values. Source review of app/api/deps.py and circulation services corroborates the role checks. The frontend holds bearer credentials in localStorage and adds them to API requests, so cookie attributes were not the applicable session mechanism. The results describe the local development frontend and proxy. Check production headers separately before release.

| Observation | Severity / risk | Root cause, impact and corrective action |
| --- | --- | --- |
| Content Security Policy and anti-framing response headers were absent | Medium / R-CIR-04 | The Vite test origin served HTML without explicit response policy. A browser loses defense in depth against unintended scripts or framing. Configure and validate CSP and frame-ancestors at the production entry point. |
| Cross-domain configuration warning on API responses | Medium tool alert / R-CIR-04 | The API defaults to a wildcard origin with credentialed CORS disabled. Inspect the actual deployment allow-list and retest with approved origins. The alert establishes a header/configuration observation. Role denials in the test still held. |
| X-Content-Type-Options missing | Low / R-CIR-04 | Development responses lack nosniff; browsers have less protection against type confusion. Set nosniff where appropriate and verify relevant response types. |
| Bearer token in browser storage | Medium / R-CIR-04 | Script-readable session storage would expose the session if a script ran in origin. Pair an enforced CSP with a reviewed storage and session-lifetime design. |
| Known dependency vulnerabilities in installed scope | None reported / R-CIR-04 | npm audit and pip-audit reported zero known vulnerabilities in the checked scope. Environment package listings and raw audit files identify the snapshot. Reaudit lockfiles and installed packages when dependencies change. |

The remaining informational scanner reports include authentication/session discovery, development bundles and a query parameter generated during the local scan. No active scanner, spider or attack automation was used.
