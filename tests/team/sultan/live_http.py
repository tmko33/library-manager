"""Exercise the complete borrow/return cycle through the running loopback API."""

import asyncio
import json
from datetime import datetime
from os import environ
from urllib.parse import urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

from httpx import AsyncClient, Response
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models import BookCopy, Fine, Loan
from tests.team.sultan.fixture import PASSWORD, make_book, require_local_database, synthetic_member

BASE_URL = environ.get("SQE_API_URL", "http://127.0.0.1:18039")
url = urlsplit(BASE_URL)
if url.scheme != "http" or url.hostname not in {"127.0.0.1", "::1", "localhost"}:
    raise ValueError("Use a local synthetic Library Manager HTTP server.")
API = "/api/v1"


def record(events: list[dict], response: Response, status: int) -> dict:
    assert response.status_code == status, response.text
    request_id = response.headers["x-request-id"]
    events.append(
        {
            "method": response.request.method,
            "path": response.request.url.path,
            "status": response.status_code,
            "request_id": request_id,
        }
    )
    return response.json()


async def main() -> None:
    require_local_database()
    key = f"http-{uuid4().hex[:8]}"
    async with AsyncSessionLocal() as session:
        member = synthetic_member(key)
        session.add(member)
        book = await make_book(session, key)
        book_id, member_id, email = book.id, member.id, member.email
        await session.commit()

    events: list[dict] = []
    async with AsyncClient(base_url=BASE_URL) as client:
        ready = await client.get("/health/ready")
        assert ready.status_code == 200 and ready.json()["database"] == "up"
        login = record(
            events,
            await client.post(f"{API}/auth/login", data={"username": email, "password": PASSWORD}),
            200,
        )
        client.headers["Authorization"] = f"Bearer {login['access_token']}"
        book_path = f"{API}/books/{book_id}"
        before = record(events, await client.get(book_path), 200)
        assert before["available_copies"] == 1
        loan = record(events, await client.post(f"{API}/loans", json={"book_id": book_id}), 201)
        assert loan["member_id"] == member_id and loan["status"] == "active"
        loan_path = f"{API}/loans/{loan['id']}"
        assert record(events, await client.get(loan_path), 200) == loan
        during = record(events, await client.get(book_path), 200)
        assert during["available_copies"] == 0
        returned = record(events, await client.post(f"{loan_path}/return"), 200)
        assert returned["status"] == "returned" and returned["returned_at"]
        assert record(events, await client.get(loan_path), 200) == returned
        after = record(events, await client.get(book_path), 200)
        assert after["available_copies"] == 1
        replay = record(events, await client.post(f"{loan_path}/return"), 422)
        assert replay["code"] == "loan_already_returned"
        assert record(events, await client.get(loan_path), 200) == returned
        fines = record(events, await client.get(f"{API}/fines"), 200)
        assert fines["total"] == 0
    async with AsyncSessionLocal() as session:
        copy = await session.get(BookCopy, loan["copy_id"])
        stored = (await session.scalars(select(Loan).where(Loan.copy_id == copy.id))).all()
        persisted_fines = (
            await session.scalars(select(Fine).where(Fine.loan_id == loan["id"]))
        ).all()
        assert copy.book_id == book_id and copy.status.value == "available"
        assert [record.id for record in stored] == [loan["id"]]
        assert stored[0].member_id == member_id and stored[0].status.value == "returned"
        assert stored[0].returned_at.isoformat() == returned["returned_at"]
        assert not persisted_fines
        database_readback = {
            "copy_id": copy.id,
            "copy_status": copy.status.value,
            "loan_count_for_copy": len(stored),
            "loan_status": stored[0].status.value,
            "fine_count": len(persisted_fines),
        }
    print(
        json.dumps(
            {
                "timestamp": datetime.now(ZoneInfo("Asia/Karachi")).isoformat(),
                "base_url": BASE_URL,
                "database_ready": True,
                "fixture": {
                    "member_id": member_id,
                    "book_id": book_id,
                    "loan_id": loan["id"],
                },
                "available_copies": [
                    before["available_copies"],
                    during["available_copies"],
                    after["available_copies"],
                ],
                "loan_states": [loan["status"], returned["status"]],
                "repeat_return": replay["code"],
                "persisted_fines": fines["total"],
                "postgresql_readback": database_readback,
                "requests": events,
                "result": "pass",
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
