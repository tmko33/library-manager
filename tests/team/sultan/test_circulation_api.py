"""Sultan's independent contract and persistence assertions for circulation."""

import asyncio
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.main import app
from app.models import BookCopy, CopyStatus, Fine, Loan, Reservation
from app.models.fine import FineStatus
from app.models.loan import LoanStatus
from app.services.loan_service import LoanService
from tests.team.sultan.fixture import make_book, make_loan
from tests.team.sultan.generate import generate

URL = "/api/v1/loans"
CASES = json.loads(Path(__file__).with_name("cases-baseline.json").read_text())
FIELDS = CASES["inputs"][f"POST {URL}"]
PATH_CASES = CASES["inputs"][f"POST {URL}/{{loan_id}}/return"]["loan_id"]


async def book_and_copy(db, key="target", quantity=1):
    book = await make_book(db, key, quantity)
    copy = await db.scalar(
        select(BookCopy).where(BookCopy.book_id == book.id).order_by(BookCopy.id)
    )
    return book, copy


async def snapshot(db, copy_id):
    copy = await db.get(BookCopy, copy_id, populate_existing=True)
    loans_query = select(Loan).where(Loan.copy_id == copy_id)
    fines_query = select(Fine).join(Loan).where(Loan.copy_id == copy_id)
    loans = (await db.scalars(loans_query.execution_options(populate_existing=True))).all()
    fines = (await db.scalars(fines_query.execution_options(populate_existing=True))).all()
    return (
        copy.status.value,
        sorted((loan.id, loan.status.value, str(loan.returned_at)) for loan in loans),
        sorted((fine.loan_id, str(fine.amount)) for fine in fines),
    )


def resolve(value, actual):
    if value == "$existing":
        return actual
    if value == "$missing":
        return actual + 10000
    if value == "$numeric_string":
        return str(actual)
    if value == "$numeric_float":
        return float(actual)
    return value


def problem(response, status, code=None):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status and body["detail"]
    assert {"type", "title", "status", "detail", "instance", "code"} <= body.keys()
    assert body["instance"] == response.request.url.path
    if code:
        assert body["code"] == code


def id_expected(label):
    if label in {
        "existing_integer",
        "coercible_integer_string",
        "coercible_integral_number",
        "minimum_+0",
    }:
        return 201
    if label in {"missing_positive_integer", "minimum_-1", "minimum_+1", "negative_integer"}:
        return 404
    return 422


@pytest.mark.parametrize(("label", "value"), FIELDS["book_id"].items())
async def test_generated_book_input(client, db_session, member, auth_headers, label, value):
    book, copy = await book_and_copy(db_session)
    copy_id = copy.id
    await db_session.commit()
    headers = auth_headers(member)
    payload = {} if value == "$omit" else {"book_id": resolve(value, book.id)}
    response = await client.post(URL, json=payload, headers=headers)
    expected = id_expected(label)
    if expected == 201:
        loan = response.json()
        assert response.status_code == 201
        assert date.fromisoformat(loan["due_date"]) - date.fromisoformat(
            loan["loan_date"]
        ) == timedelta(days=14)
        assert (await client.get(f"{URL}/{loan['id']}", headers=headers)).json() == loan
        assert await snapshot(db_session, copy_id) == (
            "on_loan",
            [(loan["id"], "active", "None")],
            [],
        )
    else:
        problem(response, expected, "book_not_found" if expected == 404 else "validation_error")
        assert await snapshot(db_session, copy_id) == ("available", [], [])


@pytest.mark.parametrize(("label", "value"), FIELDS["member_id"].items())
async def test_generated_member_input(
    client, db_session, member, librarian, auth_headers, label, value
):
    book, copy = await book_and_copy(db_session)
    assert (member.id, librarian.id) == (1, 2)
    copy_id, librarian_id = copy.id, librarian.id
    await db_session.commit()
    payload = {"book_id": book.id}
    if value != "$omit":
        payload["member_id"] = resolve(value, member.id)
    response = await client.post(URL, json=payload, headers=auth_headers(librarian))
    expected = {
        "null": 201,
        "omitted": 201,
        "minimum_+1": 201,
    }.get(label, id_expected(label))
    if expected == 201:
        assert response.status_code == 201, response.text
        loan = response.json()
        target = (
            librarian_id
            if label
            in {
                "null",
                "omitted",
                "minimum_+1",
            }
            else member.id
        )
        assert (loan["member_id"], loan["loaned_by_id"]) == (target, librarian_id)
        assert await snapshot(db_session, copy_id) == (
            "on_loan",
            [(loan["id"], "active", "None")],
            [],
        )
    else:
        problem(response, expected, "member_not_found" if expected == 404 else "validation_error")
        assert await snapshot(db_session, copy_id) == ("available", [], [])


@pytest.mark.parametrize(("label", "value"), PATH_CASES.items())
async def test_generated_return_path(client, db_session, member, auth_headers, label, value):
    _, copy = await book_and_copy(db_session)
    loan = await make_loan(db_session, copy, member)
    loan_id, copy_id = loan.id, copy.id
    await db_session.commit()
    headers = auth_headers(member)
    candidate = resolve(value, loan_id)
    if label == "object":
        candidate = "{}"
    reviewed_path = f"{URL}/{candidate}"
    read = await client.get(reviewed_path, headers=headers)
    response = await client.post(f"{reviewed_path}/return", headers=headers)
    expected = id_expected(label)
    if expected == 201:
        assert response.status_code == 200, response.text
        assert read.json()["status"] == "active"
        assert (await client.get(f"{URL}/{loan_id}", headers=headers)).json() == response.json()
        assert await snapshot(db_session, copy_id) == (
            "available",
            [(loan_id, "returned", str(date.today()))],
            [],
        )
    else:
        for outcome in (read, response):
            problem(outcome, expected, "loan_not_found" if expected == 404 else "validation_error")
        assert await snapshot(db_session, copy_id) == (
            "on_loan",
            [(loan_id, "active", "None")],
            [],
        )


@pytest.mark.parametrize(("case", "count"), CASES["boundaries"]["active_count"].items())
async def test_active_loan_boundary(client, db_session, member, auth_headers, case, count):
    book, copy = await book_and_copy(db_session)
    copy_id = copy.id
    for index in range(count):
        _, existing = await book_and_copy(db_session, f"history{index}")
        await make_loan(db_session, existing, member)
    await db_session.commit()
    response = await client.post(URL, json={"book_id": book.id}, headers=auth_headers(member))
    if count < settings.max_active_loans:
        assert response.status_code == 201, response.text
        assert (await snapshot(db_session, copy_id))[0] == "on_loan"
    else:
        problem(response, 422, "loan_limit_reached")
        assert await snapshot(db_session, copy_id) == ("available", [], [])


@pytest.mark.parametrize(("case", "days"), CASES["boundaries"]["membership_days_remaining"].items())
async def test_membership_boundary(client, db_session, member, auth_headers, case, days):
    book, copy = await book_and_copy(db_session)
    copy_id = copy.id
    member.membership_expires_at = date.today() + timedelta(days=days)
    db_session.add(member)
    await db_session.commit()
    response = await client.post(URL, json={"book_id": book.id}, headers=auth_headers(member))
    if days >= 0:
        assert response.status_code == 201, response.text
        assert (await snapshot(db_session, copy_id))[0] == "on_loan"
    else:
        problem(response, 403, "inactive_member")
        assert await snapshot(db_session, copy_id) == ("available", [], [])


@pytest.mark.parametrize(("case", "days"), CASES["boundaries"]["return_days_late"].items())
async def test_return_fine_boundary(client, db_session, member, auth_headers, case, days):
    _, copy = await book_and_copy(db_session)
    status = LoanStatus.OVERDUE if days > 0 else LoanStatus.ACTIVE
    loan = await make_loan(db_session, copy, member, days, status)
    copy_id, loan_id = copy.id, loan.id
    await db_session.commit()
    path = f"{URL}/{loan_id}/return"
    headers = auth_headers(member)
    first = await client.post(path, headers=headers)
    assert first.status_code == 200, first.text
    persisted = await snapshot(db_session, copy_id)
    fine_value = f"{Decimal(str(settings.fine_per_day)) * days:.2f}"
    fines = [(loan_id, fine_value)] if days > 0 else []
    assert persisted == ("available", [(loan_id, "returned", str(date.today()))], fines)
    if days > 0:
        fine = await db_session.scalar(select(Fine).where(Fine.loan_id == loan_id))
        assert fine.status == FineStatus.PENDING and fine.paid_at is None
    second = await client.post(path, headers=headers)
    problem(second, 422, "loan_already_returned")
    assert await snapshot(db_session, copy_id) == persisted


@pytest.mark.parametrize(
    "block", ["overdue", "fine", "foreign_queue", "no_copy", "owner_queue", "refreshed_overdue"]
)
async def test_borrow_business_rules(client, db_session, member, other_member, auth_headers, block):
    book, copy = await book_and_copy(db_session)
    copy_id = copy.id
    if block in {"overdue", "fine", "refreshed_overdue"}:
        _, other_copy = await book_and_copy(db_session, "prior")
        loan = await make_loan(db_session, other_copy, member, 1)
        if block == "fine":
            loan.status = LoanStatus.RETURNED
            loan.returned_at = date.today()
            other_copy.status = CopyStatus.AVAILABLE
            db_session.add(
                Fine(
                    loan_id=loan.id,
                    amount=Decimal("0.50"),
                    reason="Synthetic",
                    status=FineStatus.PENDING,
                )
            )
        if block == "refreshed_overdue":
            loan.status = LoanStatus.OVERDUE
    queue = None
    if block in {"foreign_queue", "owner_queue"}:
        queue = Reservation(
            book_id=book.id, member_id=(member.id if block == "owner_queue" else other_member.id)
        )
        db_session.add(queue)
    if block == "no_copy":
        copy.status = CopyStatus.MAINTENANCE
    await db_session.commit()
    before = await snapshot(db_session, copy_id)
    response = await client.post(URL, json={"book_id": book.id}, headers=auth_headers(member))
    if block == "refreshed_overdue":
        problem(response, 422, "has_overdue_loans")
        assert await snapshot(db_session, copy_id) == before
    elif block == "owner_queue":
        assert response.status_code == 201, response.text
        assert (await snapshot(db_session, copy_id))[0] == "on_loan"
        if queue is not None:
            await db_session.refresh(queue)
            assert queue.status.value == "fulfilled"
    else:
        status, code = {
            "overdue": (422, "has_overdue_loans"),
            "fine": (422, "has_unpaid_fines"),
            "foreign_queue": (409, "book_reserved"),
            "no_copy": (409, "no_copies_available"),
        }[block]
        problem(response, status, code)
        assert await snapshot(db_session, copy_id) == before


async def test_single_copy_retry_and_staff_return(
    client, db_session, member, other_member, librarian, auth_headers
):
    book, copy = await book_and_copy(db_session)
    copy_id, book_id = copy.id, book.id
    queue = Reservation(book_id=book_id, member_id=other_member.id)
    # Let the original borrower take the book before the waiting member queues.
    await db_session.commit()
    own, foreign, staff = (auth_headers(actor) for actor in (member, other_member, librarian))
    first = await client.post(URL, json={"book_id": book_id}, headers=own)
    assert first.status_code == 201, first.text
    loan_id = first.json()["id"]
    path = f"{URL}/{loan_id}/return"
    retry = await client.post(URL, json={"book_id": book_id}, headers=own)
    problem(retry, 409, "no_copies_available")
    db_session.add(queue)
    await db_session.commit()
    before = await snapshot(db_session, copy_id)
    assert before == ("on_loan", [(loan_id, "active", "None")], [])
    denied = await client.post(path, headers=foreign)
    problem(denied, 403, "forbidden")
    assert await snapshot(db_session, copy_id) == before
    returned = await client.post(path, headers=staff)
    assert returned.status_code == 200
    expected = ("available", [(loan_id, "returned", str(date.today()))], [])
    assert await snapshot(db_session, copy_id) == expected
    await db_session.refresh(queue)
    assert queue.expires_at == date.today() + timedelta(days=settings.reservation_hold_days)


async def fail_after_flush(service):
    assert isinstance(service.session, AsyncSession)
    await service.session.flush()
    assert service.session.in_transaction()
    raise RuntimeError("SQE controlled pre-commit failure after real PostgreSQL flush")


async def test_recovery_after_flushed_database_write(
    client, db_session, member, auth_headers, monkeypatch
):
    book, copy = await book_and_copy(db_session)
    copy_id, book_id = copy.id, book.id
    headers = auth_headers(member)
    await db_session.commit()
    real_commit = LoanService.commit

    with monkeypatch.context() as fault:
        fault.setattr(LoanService, "commit", fail_after_flush)
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://testserver") as failing:
            failed = await failing.post(URL, json={"book_id": book_id}, headers=headers)
        assert failed.status_code == 500
        assert await snapshot(db_session, copy_id) == ("available", [], [])
    assert LoanService.commit is real_commit
    accepted = await client.post(URL, json={"book_id": book_id}, headers=headers)
    assert accepted.status_code == 201, accepted.text
    loan_id = accepted.json()["id"]
    repeated = await client.post(URL, json={"book_id": book_id}, headers=headers)
    problem(repeated, 409, "no_copies_available")
    assert (await client.get(f"{URL}/{loan_id}", headers=headers)).json() == accepted.json()
    assert await snapshot(db_session, copy_id) == (
        "on_loan",
        [(loan_id, "active", "None")],
        [],
    )


async def test_multi_copy_repeat_has_no_duplicate_loan(client, db_session, member, auth_headers):
    book, _ = await book_and_copy(db_session, quantity=2)
    book_id = book.id
    headers = auth_headers(member)
    await db_session.commit()
    copies = (
        await db_session.scalars(select(BookCopy.id).where(BookCopy.book_id == book_id))
    ).all()
    payload = {"book_id": book_id}
    first = await client.post(URL, json=payload, headers=headers)
    assert first.status_code == 201
    second = await client.post(URL, json=payload, headers=headers)
    problem(second, 409, "duplicate_open_loan")
    for copy_id in copies:
        expected = "on_loan" if copy_id == first.json()["copy_id"] else "available"
        assert (await snapshot(db_session, copy_id))[0] == expected
    history = await client.get(URL, headers=headers)
    assert [row["id"] for row in history.json()["items"]] == [first.json()["id"]]


async def test_auth_and_self_borrow_decisions(
    client, db_session, member, other_member, auth_headers
):
    book, copy = await book_and_copy(db_session)
    book_id, copy_id = book.id, copy.id
    member_id, foreign_id = member.id, other_member.id
    member_auth = auth_headers(member)
    await db_session.commit()
    for headers, expected_status, target in [
        ({}, 401, member_id),
        ({"Authorization": "Bearer invalid-token"}, 401, member_id),
        (member_auth, 403, foreign_id),
    ]:
        result = await client.post(
            URL, json={"book_id": book_id, "member_id": target}, headers=headers
        )
        problem(result, expected_status)
        assert await snapshot(db_session, copy_id) == ("available", [], [])
    accepted = await client.post(
        URL, json={"book_id": book_id, "member_id": member_id}, headers=member_auth
    )
    assert accepted.status_code == 201
    loan_id = accepted.json()["id"]
    assert accepted.json()["member_id"] == member_id
    for path, method in [(f"{URL}/{loan_id}", "GET"), (f"{URL}/{loan_id}/return", "POST")]:
        for headers in [{}, {"Authorization": "Bearer invalid-token"}]:
            problem(await client.request(method, path, headers=headers), 401)
    assert await snapshot(db_session, copy_id) == ("on_loan", [(loan_id, "active", "None")], [])


def test_spec_change_regenerates_two_independent_boundary_sets():
    here = Path(__file__).parent
    specs = {
        name: json.loads((here / f"openapi-{name}.json").read_text())
        for name in ("baseline", "changed")
    }
    original, changed = (generate(specs[name]) for name in ("baseline", "changed"))
    assert original == CASES
    assert changed == json.loads((here / "cases-changed.json").read_text())
    assert original["inputs"] == changed["inputs"]
    assert CASES["inputs"][f"GET {URL}/{{loan_id}}"]["loan_id"] == PATH_CASES
    for fields in CASES["inputs"].values():
        for cases in fields.values():
            assert [cases[f"minimum_{delta}"] for delta in ("-1", "+0", "+1")] == [0, 1, 2]
    assert list(original["boundaries"]["active_count"].values()) == [4, 5, 6]
    assert list(changed["boundaries"]["active_count"].values()) == [2, 3, 4]
    assert list(original["boundaries"]["membership_days_remaining"].values()) == [-1, 0, 1]
    assert list(changed["boundaries"]["membership_days_remaining"].values()) == [1, 2, 3]
    assert changed["boundaries"]["return_days_late"] == original["boundaries"]["return_days_late"]


@pytest.mark.parametrize("status", list(LoanStatus))
@pytest.mark.parametrize("actor", ["owner", "other_member", "librarian", "admin"])
async def test_return_decision_matrix(
    client, db_session, member, other_member, librarian, admin, auth_headers, status, actor
):
    _, copy = await book_and_copy(db_session)
    loan = await make_loan(
        db_session, copy, member, 2 if status == LoanStatus.OVERDUE else 0, status
    )
    if status == LoanStatus.RETURNED:
        loan.returned_at = date.today()
        copy.status = CopyStatus.AVAILABLE
    copy_id, loan_id = copy.id, loan.id
    await db_session.commit()
    before = await snapshot(db_session, copy_id)
    headers = auth_headers(
        {"owner": member, "other_member": other_member, "librarian": librarian, "admin": admin}[
            actor
        ]
    )
    path = f"{URL}/{loan_id}"
    read = await client.get(path, headers=headers)
    returned = await client.post(f"{path}/return", headers=headers)
    if actor == "other_member":
        problem(read, 403, "forbidden")
        problem(returned, 403, "forbidden")
    elif status == LoanStatus.RETURNED:
        assert read.status_code == 200 and read.json()["status"] == status.value
        problem(returned, 422, "loan_already_returned")
    else:
        assert read.status_code == 200 and read.json()["status"] == status.value
        assert returned.status_code == 200, returned.text
        assert returned.json()["status"] == "returned"
        fines = (
            [(loan_id, f"{Decimal(str(settings.fine_per_day)) * 2:.2f}")]
            if status == LoanStatus.OVERDUE
            else []
        )
        assert await snapshot(db_session, copy_id) == (
            "available",
            [(loan_id, "returned", str(date.today()))],
            fines,
        )
        return
    assert await snapshot(db_session, copy_id) == before


async def test_concurrent_borrow_persists_one_loan(
    client, db_session, member, other_member, auth_headers
):
    book, copy = await book_and_copy(db_session)
    book_id, copy_id = book.id, copy.id
    await db_session.commit()
    payload = {"book_id": book_id}
    responses = await asyncio.gather(
        client.post(URL, json=payload, headers=auth_headers(member)),
        client.post(URL, json=payload, headers=auth_headers(other_member)),
    )
    accepted, rejected = sorted(responses, key=lambda response: response.status_code)
    assert accepted.status_code == 201, accepted.text
    problem(rejected, 409, "no_copies_available")
    loan_id = accepted.json()["id"]
    assert await snapshot(db_session, copy_id) == (
        "on_loan",
        [(loan_id, "active", "None")],
        [],
    )


async def test_recover_late_return_after_flushing_fine(
    client, db_session, member, auth_headers, monkeypatch
):
    _, copy = await book_and_copy(db_session)
    loan = await make_loan(db_session, copy, member, 2, LoanStatus.OVERDUE)
    copy_id, loan_id = copy.id, loan.id
    headers = auth_headers(member)
    await db_session.commit()
    path = f"{URL}/{loan_id}/return"

    with monkeypatch.context() as fault:
        fault.setattr(LoanService, "commit", fail_after_flush)
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://testserver") as failing:
            response = await failing.post(path, headers=headers)
        assert response.status_code == 500
        assert await snapshot(db_session, copy_id) == (
            "on_loan",
            [(loan_id, "overdue", "None")],
            [],
        )

    returned = await client.post(path, headers=headers)
    assert returned.status_code == 200, returned.text
    assert returned.json()["status"] == "returned"
    repeated = await client.post(path, headers=headers)
    problem(repeated, 422, "loan_already_returned")
    amount = f"{Decimal(str(settings.fine_per_day)) * 2:.2f}"
    assert await snapshot(db_session, copy_id) == (
        "available",
        [(loan_id, "returned", str(date.today()))],
        [(loan_id, amount)],
    )


async def test_same_member_concurrent_borrow_and_reborrow_after_return(
    client, db_session, member, auth_headers
):
    book, _ = await book_and_copy(db_session, quantity=2)
    await db_session.commit()
    headers = auth_headers(member)
    payload = {"book_id": book.id}
    outcomes = await asyncio.gather(
        client.post(URL, json=payload, headers=headers),
        client.post(URL, json=payload, headers=headers),
    )
    created, duplicate = sorted(outcomes, key=lambda response: response.status_code)
    assert created.status_code == 201
    problem(duplicate, 409, "duplicate_open_loan")
    returned = await client.post(f"{URL}/{created.json()['id']}/return", headers=headers)
    assert returned.status_code == 200
    reborrow = await client.post(URL, json=payload, headers=headers)
    assert reborrow.status_code == 201
    assert reborrow.json()["id"] != created.json()["id"]


async def test_circulation_openapi_documents_problem_responses(client):
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for template, method, status in [
        (URL, "post", "422"),
        (f"{URL}/{{loan_id}}", "get", "403"),
        (f"{URL}/{{loan_id}}/return", "post", "422"),
        ("/api/v1/reservations", "post", "409"),
        ("/api/v1/fines/{fine_id}", "get", "404"),
        ("/api/v1/fines/{fine_id}/pay", "post", "409"),
        ("/api/v1/fines/{fine_id}/waive", "post", "403"),
    ]:
        content = paths[template][method]["responses"][status]["content"]
        assert set(content) == {"application/problem+json"}
        assert "code" in content["application/problem+json"]["schema"]["required"]
