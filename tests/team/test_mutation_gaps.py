"""Tests added after the first mutation run on 29 November 2026.

That run left 34 surviving mutants. Fifteen of them showed real gaps in the
tests. Each test below names the mutants (S numbers) it is meant to kill; see
tests/mutation/survivor-analysis.md.
"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from app.core.exceptions import (
    BusinessRuleError,
    InactiveMemberError,
    RenewalLimitReachedError,
)
from app.models.book import Book
from app.models.book_copy import BookCopy, CopyStatus
from app.models.loan import Loan, LoanStatus
from app.models.member import Member
from app.models.reservation import Reservation, ReservationStatus
from app.repositories.book_repository import BookRepository
from app.repositories.copy_repository import CopyRepository
from app.repositories.fine_repository import FineRepository
from app.repositories.loan_repository import LoanRepository
from app.repositories.member_repository import MemberRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.loan_service import LoanService
from app.services.reservation_service import ReservationService

# Database ids soon pass 256. Python reuses one object for each small number, so
# a wrong "is" comparison only shows up with larger ids like these.
MEMBER = 1000
LOWER_ID = 999
HIGHER_ID = 1001
BOOK_ID = 3
COPY_ID = 7
LOAN_ID = 4

# Expected values come from the documented business rules, not from the code.
MAX_RENEWALS = 2
HOLD_DAYS = 3


def new_id(value: int) -> int:
    """A separate number object, like an id read from a request or the database."""
    return int(str(value))


def day(offset: int) -> date:
    """Today plus ``offset`` days."""
    return date.today() + timedelta(days=offset)


def fake_session() -> MagicMock:
    session = MagicMock()
    session.commit = AsyncMock()
    return session


def member(expires_at: date | None = None) -> Member:
    return Member(id=new_id(MEMBER), is_active=True, membership_expires_at=expires_at)


def reservation(member_id: int, expires_at: date | None = None) -> Reservation:
    return Reservation(
        book_id=BOOK_ID,
        member_id=new_id(member_id),
        status=ReservationStatus.PENDING,
        expires_at=expires_at,
    )


@pytest.fixture
def loans() -> LoanService:
    """A LoanService in which, by default, every borrow condition is satisfied."""
    session = fake_session()
    service = LoanService(session)
    service.members = create_autospec(MemberRepository, instance=True)
    service.loans = create_autospec(LoanRepository, instance=True)
    service.fines = create_autospec(FineRepository, instance=True)
    service.books = create_autospec(BookRepository, instance=True)
    service.copies = create_autospec(CopyRepository, instance=True)
    service.reservations = create_autospec(ReservationRepository, instance=True)

    service.members.get.return_value = member()
    service.loans.has_overdue_for_member.return_value = False
    service.loans.has_open_for_title.return_value = False
    service.fines.count_unpaid_for_member.return_value = 0
    service.loans.count_active_for_member.return_value = 0
    service.books.get_detailed.return_value = Book(id=BOOK_ID, title="Rayuela")
    service.reservations.get_expired_pending.return_value = []
    service.reservations.get_pending_for_book.return_value = []
    service.copies.get_available_copy.return_value = BookCopy(
        id=COPY_ID, book_id=BOOK_ID, status=CopyStatus.AVAILABLE
    )
    return service


async def borrow(service: LoanService) -> Loan:
    # After saving, the service reloads the loan: hand back the one it added.
    service.loans.get_detailed.side_effect = lambda _id: service.session.add.call_args.args[0]
    return await service.borrow(member_id=new_id(MEMBER), book_id=BOOK_ID)


def stored_loan(service: LoanService, *, renewals: int = 0) -> Loan:
    loan = Loan(
        id=LOAN_ID,
        member_id=new_id(MEMBER),
        copy=BookCopy(id=COPY_ID, book_id=BOOK_ID, status=CopyStatus.ON_LOAN),
        due_date=day(7),
        status=LoanStatus.ACTIVE,
        returned_at=None,
        renewals=renewals,
    )
    service.loans.get_detailed.return_value = loan
    return loan


# ---------------------------------------------------------------- waiting queue


async def test_first_in_queue_borrows_while_another_member_waits_behind(loans):
    """Kills S08, S09, S11, S13: only the first reservation is fulfilled."""
    own = reservation(MEMBER)
    behind = reservation(HIGHER_ID)
    loans.reservations.get_pending_for_book.return_value = [own, behind]

    loan = await borrow(loans)

    assert loan.member_id == MEMBER
    assert own.status == ReservationStatus.FULFILLED
    assert behind.status == ReservationStatus.PENDING


@pytest.mark.parametrize("first_in_queue", [LOWER_ID, HIGHER_ID], ids=["lower_id", "higher_id"])
async def test_borrow_is_refused_when_someone_else_is_first(loans, first_in_queue):
    """Kills S06, S07: second place in the queue is not enough."""
    loans.reservations.get_pending_for_book.return_value = [
        reservation(first_in_queue),
        reservation(MEMBER),
    ]

    with pytest.raises(BusinessRuleError) as error:
        await borrow(loans)

    assert error.value.code == "book_reserved"
    loans.session.commit.assert_not_awaited()


async def test_returning_a_book_keeps_the_first_persons_hold_date(loans):
    """Kills S27: someone waiting behind must not restart the first hold."""
    stored_loan(loans)
    first = reservation(LOWER_ID, expires_at=day(1))
    second = reservation(HIGHER_ID)
    loans.reservations.get_pending_for_book.return_value = [first, second]
    loans.fines.get_by_loan.return_value = None

    await loans.return_loan(LOAN_ID)

    assert first.expires_at == day(1)
    assert second.expires_at is None


# ---------------------------------------------------------------------- renewal


@pytest.mark.parametrize("waiting", [LOWER_ID, HIGHER_ID], ids=["lower_id", "higher_id"])
async def test_renewal_is_refused_for_any_other_waiting_member(loans, waiting):
    """Kills S23: the other member's id may be lower or higher."""
    loan = stored_loan(loans)
    loans.reservations.get_pending_for_book.return_value = [reservation(waiting)]

    with pytest.raises(BusinessRuleError) as error:
        await loans.renew_loan(LOAN_ID)

    assert error.value.code == "book_reserved"
    assert loan.renewals == 0


async def test_own_reservation_does_not_block_renewal_for_a_large_id(loans):
    """Kills S24: equal ids must be compared by value."""
    loan = stored_loan(loans)
    loans.reservations.get_pending_for_book.return_value = [reservation(MEMBER)]

    await loans.renew_loan(LOAN_ID)

    assert loan.renewals == 1


async def test_renewal_is_refused_above_the_renewal_limit(loans):
    """Kills S21, S22: more than the limit is refused too, not only exactly it."""
    loan = stored_loan(loans, renewals=MAX_RENEWALS + 1)

    with pytest.raises(RenewalLimitReachedError):
        await loans.renew_loan(LOAN_ID)

    assert loan.renewals == MAX_RENEWALS + 1


# ------------------------------------------------------------------- membership


def test_membership_that_expires_tomorrow_can_borrow():
    """Kills S26: a future expiry date is still valid."""
    LoanService._ensure_membership_active(member(expires_at=day(1)), day(0))


def test_account_without_an_active_flag_is_refused():
    """Kills S25: when in doubt, the account is treated as not active."""
    with pytest.raises(InactiveMemberError):
        LoanService._ensure_membership_active(object(), day(0))


async def test_membership_that_expires_tomorrow_can_reserve():
    """Kills S30: a future expiry date is still valid."""
    service = ReservationService(fake_session())
    service.reservations = create_autospec(ReservationRepository, instance=True)
    service.books = create_autospec(BookRepository, instance=True)
    service.members = create_autospec(MemberRepository, instance=True)
    service.members.get.return_value = member(expires_at=day(1))
    service.books.get_detailed.return_value = Book(
        id=BOOK_ID, title="Rayuela", copies=[BookCopy(status=CopyStatus.ON_LOAN)]
    )
    service.reservations.get_pending_for_member.return_value = None
    service.reservations.count_pending_for_member.return_value = 0
    service.reservations.get_detailed.side_effect = lambda _id: (
        service.reservations.add.await_args.args[0]
    )

    created = await service.create_reservation(member_id=new_id(MEMBER), book_id=BOOK_ID)

    assert created.status == ReservationStatus.PENDING
    service.session.commit.assert_awaited_once()


def test_hold_window_start_can_be_called_on_a_service_object():
    """Kills S34: it is a static method, so an instance call works too."""
    service = ReservationService(fake_session())

    assert service.hold_window_start(date(2026, 1, 1)) == date(2026, 1, 1 + HOLD_DAYS)
