# Surviving mutants: analysis

First mutation run, 29 November 2026: 322 mutants run, 288 killed, 34 survived, score 89.44%. The tool's output is in commit `d83a25c` (`tests/mutation/results/`).

Result of the analysis: **15 test gaps** and **19 equivalent mutants**. Equivalent means no difference in behaviour with the current status values and callers.

The S numbers follow the survivor list of that first run. Tests for the gaps are in `tests/team/test_mutation_gaps.py`.

| ID | File | Line | Change | Verdict | Why it survived | Added test |
| --- | --- | --- | --- | --- | --- | --- |
| S01 | fine_service.py | 20 | `*` → `/` | Equivalent | Callers pass these arguments by name, so they behave the same. Only the signature is looser. | None |
| S02 | fine_service.py | 38 | `!=` → `is not` | Equivalent | Status values are single enum objects, so `is`/`is not` gives the same answer as `==`/`!=`. | None |
| S03 | fine_service.py | 51 | `!=` → `is not` | Equivalent | Status values are single enum objects, so `is`/`is not` gives the same answer as `==`/`!=`. | None |
| S04 | loan_service.py | 52 | `*` → `/` | Equivalent | Callers pass these arguments by name, so they behave the same. Only the signature is looser. | None |
| S05 | loan_service.py | 78 | `*` → `/` | Equivalent | Callers pass these arguments by name, so they behave the same. Only the signature is looser. | None |
| S06 | loan_service.py | 103 | `queue[0]` → `queue[-1]` | Test gap | No test had two people waiting, so first and last were the same. | other member first, borrower second |
| S07 | loan_service.py | 103 | `!=` → `>` | Test gap | The other member always had a higher id. | other member with a lower id |
| S08 | loan_service.py | 103 | `!=` → `is not` | Test gap | Only small ids were used. Python reuses small numbers, so `is` looked correct. Above 256 the first person in the queue would be refused. | borrow with id 1000 |
| S09 | loan_service.py | 126 | `queue[0]` → `queue[-1]` | Test gap | No test had two people waiting. | two people waiting |
| S10 | loan_service.py | 126 | `==` → `>=` | Equivalent | Line 103 already rejects every case where the first id differs, so here the ids are always equal. | None |
| S11 | loan_service.py | 126 | `==` → `is` | Test gap | Only small ids were used. Above 256 the reservation would not be marked fulfilled. | borrow with id 1000 |
| S12 | loan_service.py | 126 | `==` → `<=` | Equivalent | Same reason as S10. | None |
| S13 | loan_service.py | 127 | `queue[0]` → `queue[-1]` | Test gap | No test had two people waiting. | check which reservation is fulfilled |
| S14 | loan_service.py | 132 | `*` → `/` | Equivalent | The only caller passes `loan_id` by position and the other argument by name. Passing `loan_id` by name would now fail, but no code does that. | None |
| S15 | loan_service.py | 136 | `==` → `>=` | Equivalent | `"returned"` sorts after `"active"` and `"overdue"`, so only it satisfies `>=`. A new status could change this. | None |
| S16 | loan_service.py | 136 | `==` → `is` | Equivalent | Status values are single enum objects, so `is`/`is not` gives the same answer as `==`/`!=`. | None |
| S17 | loan_service.py | 139 | `max(0, …)` → `max(-1, …)` | Equivalent | The value is only used when it is above 0. | None |
| S18 | loan_service.py | 144 | `> 0` → `!= 0` | Equivalent | `late_days` is never negative. | None |
| S19 | loan_service.py | 155 | `==` → `>=` | Equivalent | Same reason as S15. | None |
| S20 | loan_service.py | 155 | `==` → `is` | Equivalent | Status values are single enum objects, so `is`/`is not` gives the same answer as `==`/`!=`. | None |
| S21 | loan_service.py | 157 | `>=` → `==` | Test gap | Only exactly 2 renewals was tested, not more. | 3 renewals |
| S22 | loan_service.py | 157 | `>=` → `is` | Test gap | Same reason as S21. | 3 renewals |
| S23 | loan_service.py | 163 | `!=` → `>` | Test gap | The waiting member always had a higher id. | waiting member with a lower id |
| S24 | loan_service.py | 163 | `!=` → `is not` | Test gap | Only small ids were used. Above 256 a member's own reservation would block renewal. | renew with id 1000 |
| S25 | loan_service.py | 190 | default `False` → `True` | Test gap | No test passed an object without the active flag. The application always passes a member, so the risk is low. | object without the flag |
| S26 | loan_service.py | 193 | `<` → `!=` | Test gap | No test used a future expiry date. Such members would be refused. | membership expiring tomorrow |
| S27 | loan_service.py | 218 | `queue[0]` → `queue[-1]` | Test gap | No test had a dated first hold with another person behind. | first dated, second not |
| S28 | reservation_service.py | 35 | `*` → `/` | Equivalent | Callers pass these arguments by name, so they behave the same. Only the signature is looser. | None |
| S29 | reservation_service.py | 56 | `*` → `/` | Equivalent | Callers pass these arguments by name, so they behave the same. Only the signature is looser. | None |
| S30 | reservation_service.py | 62 | `<` → `!=` | Test gap | No test used a future expiry date. Such members would be refused. | membership expiring tomorrow |
| S31 | reservation_service.py | 78 | `> 0` → `!= 0` | Equivalent | A count of copies is never negative. | None |
| S32 | reservation_service.py | 96 | `!=` → `is not` | Equivalent | Status values are single enum objects, so `is`/`is not` gives the same answer as `==`/`!=`. | None |
| S33 | reservation_service.py | 96 | `!=` → `<` | Equivalent | `"pending"` sorts after every other reservation status, so `<` selects the same ones. A new status could change this. | None |
| S34 | reservation_service.py | 116 | `@staticmethod` removed | Test gap | It was only called on the class. The function is not used elsewhere in the application, so the risk is low. | call on a service object |
