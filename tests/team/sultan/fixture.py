"""Synthetic circulation records for integration and local browser runs."""

from datetime import date, timedelta

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models import Book, BookCopy, Branch, Loan, Member
from app.models.book_copy import CopyStatus
from app.models.loan import LoanStatus

PASSWORD = "test-circulation-123"


def require_local_database() -> None:
    """Prevent standalone fixture scripts from writing to a remote database."""
    database = make_url(settings.database_url)
    if database.host not in {"127.0.0.1", "::1", "localhost"}:
        raise RuntimeError("Use a dedicated loopback PostgreSQL database for synthetic fixtures.")


async def make_book(session: AsyncSession, key: str, quantity: int = 1) -> Book:
    branch = Branch(name=f"SQE {key}", address="1 Test Road", city="Synthetic")
    book = Book(isbn=f"SQE-{key}", title=f"SQE {key}")
    session.add_all(
        [
            BookCopy(book=book, branch=branch, inventory_code=f"SQE-{key}-{i}")
            for i in range(quantity)
        ]
        or [book]
    )
    await session.flush()
    return book


async def make_loan(
    session: AsyncSession,
    copy: BookCopy,
    member: Member,
    days_late: int = -14,
    status: LoanStatus = LoanStatus.ACTIVE,
) -> Loan:
    today = date.today()
    copy.status = CopyStatus.ON_LOAN
    loan = Loan(
        copy_id=copy.id,
        member_id=member.id,
        loan_date=today - timedelta(days=15),
        due_date=today - timedelta(days=days_late),
        status=status,
    )
    session.add(loan)
    await session.flush()
    return loan


def synthetic_member(key: str) -> Member:
    return Member(
        email=f"{key}@sample.org",
        full_name=f"SQE {key}",
        hashed_password=hash_password(PASSWORD),
    )
