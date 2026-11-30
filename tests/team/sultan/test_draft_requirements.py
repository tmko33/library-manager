"""Additional PostgreSQL integration acceptance cases from the team's FR log."""

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.models import Fine, Reservation
from app.models.fine import FineStatus
from tests.team.sultan.fixture import make_loan
from tests.team.sultan.test_circulation_api import (
    CASES,
    URL,
    book_and_copy,
    id_expected,
    problem,
    resolve,
    snapshot,
)

RESERVATIONS = "/api/v1/reservations"
FINES = "/api/v1/fines"
RESERVE_FIELDS = CASES["inputs"][f"POST {RESERVATIONS}"]
FINE_FIELDS = CASES["inputs"][f"GET {FINES}/{{fine_id}}"]["fine_id"]


async def test_fr4_deactivated_member_cannot_borrow(
    client, db_session, member, librarian, auth_headers
):
    book, copy = await book_and_copy(db_session)
    member.is_active = False
    db_session.add(member)
    await db_session.commit()
    before = await snapshot(db_session, copy.id)
    own = await client.post(URL, json={"book_id": book.id}, headers=auth_headers(member))
    problem(own, 401)
    staff = await client.post(
        URL, json={"book_id": book.id, "member_id": member.id}, headers=auth_headers(librarian)
    )
    problem(staff, 403, "inactive_member")
    assert await snapshot(db_session, copy.id) == before


@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_fr5_fr9_fifo_and_hold_boundary(
    client, db_session, member, other_member, librarian, admin, auth_headers, offset
):
    book, copy = await book_and_copy(db_session)
    await make_loan(db_session, copy, admin)
    await db_session.commit()
    loan = (await snapshot(db_session, copy.id))[1][0][0]
    headers = [auth_headers(actor) for actor in (member, other_member)]
    reservations = []
    for actor_headers in headers:
        reserved = await client.post(RESERVATIONS, json={"book_id": book.id}, headers=actor_headers)
        assert reserved.status_code == 201, reserved.text
        reservations.append(reserved.json()["id"])
    returned = await client.post(f"{URL}/{loan}/return", headers=auth_headers(librarian))
    assert returned.status_code == 200, returned.text
    first = await db_session.get(Reservation, reservations[0], populate_existing=True)
    second = await db_session.get(Reservation, reservations[1], populate_existing=True)
    assert first.expires_at == date.today() + timedelta(days=3)
    assert second.expires_at is None
    first.expires_at = date.today() + timedelta(days=offset)
    await db_session.commit()
    later = await client.post(URL, json={"book_id": book.id}, headers=headers[1])
    if offset < 0:
        assert later.status_code == 201, later.text
        assert later.json()["member_id"] == other_member.id
        expected = ("expired", "fulfilled")
    else:
        problem(later, 409, "book_reserved")
        earlier = await client.post(URL, json={"book_id": book.id}, headers=headers[0])
        assert earlier.status_code == 201, earlier.text
        assert earlier.json()["member_id"] == member.id
        expected = ("fulfilled", "pending")
    await db_session.refresh(first)
    await db_session.refresh(second)
    assert (first.status.value, second.status.value) == expected
    assert (await snapshot(db_session, copy.id))[0] == "on_loan"


@pytest.mark.parametrize("field", ["book_id", "member_id"])
@pytest.mark.parametrize(
    "label", list(dict.fromkeys(label for fields in RESERVE_FIELDS.values() for label in fields))
)
async def test_fr6_generated_reservation_inputs(
    client, db_session, member, librarian, admin, auth_headers, field, label
):
    book, copy = await book_and_copy(db_session)
    assert (book.id, member.id, librarian.id) == (1, 1, 2)
    await make_loan(db_session, copy, admin)
    await db_session.commit()
    # Reserving is the next action after the unavailable borrow is refused.
    refused = await client.post(URL, json={"book_id": book.id}, headers=auth_headers(member))
    problem(refused, 409, "no_copies_available")
    value = RESERVE_FIELDS[field][label]
    payload = {"book_id": book.id, "member_id": member.id}
    if value == "$omit":
        del payload[field]
    else:
        payload[field] = resolve(value, book.id if field == "book_id" else member.id)
    result = await client.post(RESERVATIONS, json=payload, headers=auth_headers(librarian))
    expected = id_expected(label)
    if field == "member_id" and label in {"null", "omitted", "minimum_+1"}:
        expected = 201
    if expected == 201:
        assert result.status_code == 201, result.text
        row = result.json()
        default = field == "member_id" and label in {"null", "omitted", "minimum_+1"}
        target = librarian.id if default else member.id
        assert (row["status"], row["member_id"], row["book_id"]) == ("pending", target, book.id)
        saved = await client.get(f"{RESERVATIONS}/{row['id']}", headers=auth_headers(librarian))
        assert saved.json() == row
    else:
        problem(result, expected)
    stored = (await db_session.scalars(select(Reservation))).all()
    assert len(stored) == int(expected == 201)


async def late_fine(client, db_session, member, auth_headers):
    _, copy = await book_and_copy(db_session)
    loan = await make_loan(db_session, copy, member, 2)
    await db_session.commit()
    returned = await client.post(f"{URL}/{loan.id}/return", headers=auth_headers(member))
    assert returned.status_code == 200, returned.text
    fine = await db_session.scalar(select(Fine).where(Fine.loan_id == loan.id))
    assert fine.status == FineStatus.PENDING and fine.paid_at is None
    return fine.id


@pytest.mark.parametrize("state", ["pending", "paid", "waived"])
@pytest.mark.parametrize("action", ["pay", "waive"])
@pytest.mark.parametrize("role", ["member", "librarian", "admin"])
async def test_fr10_fr11_fine_role_and_state(
    client, db_session, member, librarian, admin, auth_headers, state, action, role
):
    fine_id = await late_fine(client, db_session, member, auth_headers)
    path = f"{FINES}/{fine_id}"
    admin_headers = auth_headers(admin)
    if state != "pending":
        settle = await client.post(
            f"{path}/{'pay' if state == 'paid' else 'waive'}", headers=admin_headers
        )
        assert settle.status_code == 200 and settle.json()["status"] == state
    before = (await client.get(path, headers=admin_headers)).json()
    actors = {"member": member, "librarian": librarian, "admin": admin}
    result = await client.post(f"{path}/{action}", headers=auth_headers(actors[role]))
    if role == "member" or (role == "librarian" and action == "waive"):
        problem(result, 403, "forbidden")
        expected = before
    elif state != "pending":
        problem(result, 409, "fine_not_pending")
        expected = before
    else:
        assert result.status_code == 200, result.text
        expected = before | {
            "status": "paid" if action == "pay" else "waived",
            "paid_at": str(date.today()) if action == "pay" else None,
        }
        assert result.json() == expected
    assert (await client.get(path, headers=admin_headers)).json() == expected


@pytest.mark.parametrize("operation", ["read", "pay", "waive"])
@pytest.mark.parametrize(("label", "value"), FINE_FIELDS.items())
async def test_fr10_fr11_generated_fine_path(
    client, db_session, member, admin, auth_headers, operation, label, value
):
    fine_id = await late_fine(client, db_session, member, auth_headers)
    candidate = resolve(value, fine_id)
    candidate_path = f"{FINES}/{candidate}"
    headers = auth_headers(admin)
    if operation == "read":
        response = await client.get(candidate_path, headers=headers)
    else:
        response = await client.post(f"{candidate_path}/{operation}", headers=headers)
    expected = id_expected(label)
    if expected == 201:
        assert response.status_code == 200, response.text
        state = {"read": "pending", "pay": "paid", "waive": "waived"}[operation]
    else:
        problem(response, expected)
        state = "pending"
    assert (await client.get(f"{FINES}/{fine_id}", headers=headers)).json()["status"] == state
