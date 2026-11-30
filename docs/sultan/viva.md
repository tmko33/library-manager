# Sultan’s viva notes

Run the live circulation demonstration with Library Manager’s local API and development database up.

```sh
python -m tests.team.sultan.live_http
```

Explain why an active loan and a drop from one available copy to zero are both needed to verify borrow. Returning must persist the same loan ID as returned and restore one available copy. A repeat must be rejected and leave the loan and fines unchanged. The JSON log includes the request IDs for each actual HTTP response.

For a decision-table demonstration, run this against the dedicated PostgreSQL test database:

```sh
pytest -v -k return_decision_matrix tests/team/sultan
```

Explain the twelve combinations of the four actors and three starting loan states. The other member is forbidden, the owner, librarian, or administrator can return an active or overdue loan, and a second authorized return is rejected. Readbacks verify that rejected operations preserve all checked records.

For the OpenAPI change demonstration, regenerate vectors and run the focused assertion:

```sh
python -m tests.team.sultan.generate tests/team/sultan/openapi-changed.json /tmp/sqe-changed.json
diff -u tests/team/sultan/cases-baseline.json /tmp/sqe-changed.json
pytest -v -k spec_change_regenerates tests/team/sultan
```

Predict the effect of actually applying the proposed rules: three active loans and an expiry one day away are accepted by the original rules when the other conditions pass, and both would be rejected by the proposed rules. The regeneration assertion checks changed input vectors, and the application still uses its original settings and membership logic.
