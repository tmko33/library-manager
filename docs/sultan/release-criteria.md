# Proposed circulation release criteria

Treat the following as Sultan’s proposed scope-level gates for the shared team report. The team determines the overall decision.

1. Eligibility (R-CIR-02). Every blocked fixture, including a persisted overdue loan, rejects new borrowing and leaves the loan and copy unchanged.
2. Duplicate prevention (R-CIR-03). A repeated borrow adds zero further loan records regardless of available copy count. A repeated return adds zero further fines and leaves the returned state unchanged.
3. Read performance (R-CIR-06). Each of the four k6 trials must have loan-read p95 ≤ 500 ms and an unexpected-failure rate < 1%. See the pre-run performance protocol.
4. Recovery (R-CIR-05). Controlled failures before commit roll back both a new borrow and a late return. Retrying the borrow creates one loan. Retrying the return creates one fine and restores the copy. Repeating either successful request in its recovery fixture causes no extra write.

## Observed outcomes on the tested baseline

1. Fail. LM-SQ-01: a loan already marked overdue allowed a new borrow.
2. Fail. LM-SQ-02: a repeated request with another copy available created a second loan. The repeated-return fine check passed.
3. Pass. Four of four k6 trials met both thresholds. p95 was 15.852–19.798 ms; unexpected failures were 0% in every trial.
4. Pass. Both forced pre-commit failures left the stored state unchanged. The restored borrow created one loan. The restored late return made the copy available and created one fine. Repeating either request in its recovery fixture caused no extra write.

Recommendation for circulation: hold pending triage and a rerun of the failed gates.

## Draft requirement acceptance follow-up

The final acceptance run reproduced the baseline FR1 redirect failure and the FR13 librarian isolation failure. The separate FR1 retest passed against frontend commit `87f2bdb`, using the baseline backend. FR13 remains open on all three librarian personal pages and adds a reason to hold. [Acceptance decisions and evidence](draft-acceptance.md)
