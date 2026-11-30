# UC01: Borrow a book

Replaces the template's "save a rectangle and verify it after reopening", which
does not fit a library system. **The team still has to confirm this replacement.**

| Item | Description |
| --- | --- |
| Primary actor | Member |
| Goal | Borrow a book and find the loan saved afterwards |
| Preconditions | The system is running with demo data. The member has an account. The title exists with a copy. |
| Trigger | The member opens a book and chooses **Pedir préstamo** |
| Business rules | BR1: at most 5 active loans. BR2: the account is active and the membership has not expired. BR5: the first member in the reservation queue has priority. BR6: borrowing marks the copy as on loan and sets the due date 14 days ahead. A member with overdue loans or unpaid fines is also refused. |

## Main flow

1. The member logs in.
2. The member searches the catalogue and opens the title.
3. The system shows that a copy is available.
4. The member chooses **Pedir préstamo**.
5. The system checks the business rules and saves the loan.
6. The system confirms the loan and shows no copies available.
7. The member opens **Mis préstamos** and reloads the page.
8. The system still shows the loan as active with its due date.

**Success postconditions:** exactly one new loan exists for the member and title;
its status is active, with no return date and no renewals; the due date is 14 days
after the loan date; the title has one available copy fewer.

## Alternative flows

| ID | At step | Condition | Steps | Postcondition |
| --- | --- | --- | --- | --- |
| A1 | 1 | The visitor is not logged in | Opens the title, chooses **Ingresar para pedir**, logs in, is returned to the same title and continues at step 4 | Success postconditions |
| A2 | 3 | No copy is available | Chooses **Reservar**; the system adds the member to the queue; the reservation is shown after a reload | One pending reservation, no loan |
| A3 | 3 | A copy was returned and the member is first in the queue | Continues at step 4 | Success postconditions, and the reservation is fulfilled |

## Exception flows

| ID | At step | Condition | System response | Postcondition |
| --- | --- | --- | --- | --- |
| E1 | 5 | The member already has 5 active loans | Shows "The member already has 5 active loans." | Still 5 loans; the copy stays available |
| E2 | 5 | Another member is first in the queue | Shows "This title is reserved for another member in the waiting queue." | No loan; the other reservation stays pending |
| E3 | 5 | The membership has expired | Shows "This membership has expired." | No loan; the copy stays available |

## Automation

File: `uc01-borrow-a-book.spec.ts`. Each flow is one test with the same ID
(UC01-M, A1 to A3, E1 to E3). Each test creates its own members and book through
the API, acts in the browser, then checks the saved data through the API.

Run from the project root:

```powershell
docker compose up -d --build
docker compose exec api python -m scripts.seed
cd tests\team\e2e
npm install
npx playwright install chromium
npx playwright test
```

Each run adds test members and books to the local database.
