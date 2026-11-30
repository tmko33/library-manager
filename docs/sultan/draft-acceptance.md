# Sultan’s draft requirement acceptance handoff

The team log supplies FR1–FR13. Sultan’s workstream exercised all thirteen with recorded results. The functional wording remains a team draft pending approval. The application baseline used in this acceptance run is `df9d9c8`.

- **Passed on the baseline:** FR2 and FR4–FR12. The expanded API suite adds direct PostgreSQL evidence for loan duration, deactivated membership, reservations and hold priority, pending fines, payment and waiver, and administrator returns.
- **FR1:** failed on the baseline. UC03-A1 passed when rerun with frontend commit `87f2bdb` from the team fix branch, using the same baseline backend. Keep branch results separate until the fix lands and the shared baseline is retested.
- **FR3:** the cap, unpaid fine and past-due active cases passed. A persisted overdue status still allowed a borrow. The release gate fails (LM-SQ-01).
- **FR13:** ordinary-member checks passed on My Loans, My Reservations and My Account. A librarian saw other users’ seeded records on all three pages. The release issue remains DEF-003.
- **Additional release criteria:** single-copy concurrent borrowing and both recovery tests passed. Identical multi-copy borrow replay still creates a new loan (LM-SQ-02). The four prior k6 trials on the same backend and script passed.

**Execution record.** The API run contains 154 passes and two expected failures that reproduced defects. Browser baseline results are 12 passes and four failures. The isolated redirect retest adds one pass. All measurements and screenshots are original tool output. The acceptance run and the earlier run directories are retained separately.

**Recommendation.** Hold circulation until eligibility, multi-copy replay and staff personal-page isolation pass. Keep the verified redirect fix eligible for team review and shared-baseline retest. Team approval and personal student verification are recorded separately from automated evidence.

[Crosswalk](requirements-crosswalk.md) · [API output](evidence/acceptance/api/pytest.txt) · [Baseline browser report](evidence/acceptance/browser/playwright-report/index.html) · [Redirect retest](evidence/acceptance/redirect-fix/playwright-report/index.html) · [Release criteria](release-criteria.md)
