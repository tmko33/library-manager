# UC02: Process a return and verify the fine

Replaces the template's "open a submitted job as the reviewer and verify the
handoff and saved data", which does not fit a library system. **The team still has
to confirm this replacement.** The handoff here is from the member, who borrowed
the book, to the librarian, who records its return.

| Item | Description |
| --- | --- |
| Primary actor | Librarian (an administrator in A3) |
| Goal | Record a returned book, settle any fine and find both saved afterwards |
| Preconditions | The system is running with demo data. A member has a loan. |
| Trigger | The librarian chooses **Devolver** for the loan in the staff panel |
| Business rules | BR3: only a pending fine can be paid or waived. BR4: a late return is fined 0.50 per day overdue. BR7: a loan can be returned only once. BR8: a returned copy is held for 3 days for the first member in the reservation queue. BR9: staff can take payment; only an administrator can waive a fine. |

## Main flow

Starting condition: the loan is 3 days overdue.

1. The librarian logs in.
2. The librarian opens **Panel**, then **Préstamos**.
3. The librarian chooses **Devolver** for the member's loan.
4. The system records the return, frees the copy and creates a fine of 1.50.
5. The librarian opens **Multas** and sees the pending fine.
6. The librarian chooses **Pagar**.
7. The system marks the fine as paid.
8. The librarian reloads the page.
9. The system still shows the fine as paid.

**Success postconditions:** the loan is returned with today's date; the copy is
available; exactly one fine of 1.50 exists for the loan, with status paid and a
payment date.

## Alternative flows

| ID | At step | Condition | Steps | Postcondition |
| --- | --- | --- | --- | --- |
| A1 | 4 | The loan is not overdue | The system records the return and the use case ends | Loan returned, copy available, no fine |
| A2 | 4 | Another member is waiting for the title (loan not overdue) | The system also holds the copy for that member | Reservation still pending, expiring in 3 days |
| A3 | 6 | An administrator decides not to charge | The administrator chooses **Condonar** and reloads | Fine waived, no payment date, no more actions offered |

## Exception flows

| ID | At step | Condition | System response | Postcondition |
| --- | --- | --- | --- | --- |
| E1 | 3 | Another staff member already returned the loan while the list was open | Shows "Loan N has already been returned." | Loan returned once; still exactly one fine |
| E2 | 6 | Another staff member already took the payment while the list was open | Shows "Only pending fines can be paid." | Fine stays paid with the same payment date |
| E3 | 2 | A member, not staff, tries to open the staff panel | Goes to the catalogue; the API refuses a payment with HTTP 403 | Fine stays pending |
| E4 | 6 | The librarian tries to waive the fine, which only an administrator may do | No **Condonar** button is shown; the API refuses a direct waive request with HTTP 403 | Fine stays pending with no payment date |

## Automation

File: `uc02-process-a-return.spec.ts`. Each flow is one test with the same ID
(UC02-M, A1 to A3, E1 to E4). Each test creates its own member, book and loan
through the API, acts in the browser, then checks the saved data through the API.

The API cannot create an overdue loan, so `support/db.ts` moves the loan's dates
into the past with SQL in the local database container. The tests therefore need
the database started by `docker compose`.

Run from the project root:

```powershell
docker compose up -d --build
docker compose exec api python -m scripts.seed
cd tests\team\e2e
npm install
npx playwright install chromium
npx playwright test uc02
```

Each run adds test members, books, loans and fines to the local database.
