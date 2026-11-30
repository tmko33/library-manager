"""White-box basis path tests for LoanService.borrow.

One test per feasible independent path of the control flow graph with the
compound conditions split (N = 27, E = 36, V(G) = 11). The path that takes the
false edge of node 22b cannot happen, so there are 10 tests, not 11.

The repositories and the database session are replaced by fakes. No database is
needed, and each test controls the outcome of every decision directly.
"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from app.core.exceptions import (
    BookNotFoundError,
    BusinessRuleError,
    HasOverdueLoansError,
    HasUnpaidFinesError,
    LoanLimitReachedError,
    MemberNotFoundError,
    NoCopiesAvailableError,
)
from app.models.book import Book
from app.models.book_copy import BookCopy, CopyStatus
from app.models.loan import LoanStatus
from app.models.member import Member
from app.models.reservation import Reservation, ReservationStatus
from app.repositories.book_repository import BookRepository
from app.repositories.copy_repository import CopyRepository
from app.repositories.fine_repository import FineRepository
from app.repositories.loan_repository import LoanRepository
from app.repositories.member_repository import MemberRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.loan_service import LoanService

MEMBER_ID = 1
OTHER_MEMBER_ID = 2
BOOK_ID = 3
COPY_ID = 7
STAFF_ID = 9

# Expected values come from the documented business rules, not from the code.
LOAN_LIMIT = 5
LOAN_DAYS = 14


@pytest.fixture
def available_copy() -> BookCopy:
    return BookCopy(id=COPY_ID, book_id=BOOK_ID, status=CopyStatus.AVAILABLE)


@pytest.fixture
def service(available_copy: BookCopy) -> LoanService:
    """A LoanService in which, by default, every borrow condition is satisfied."""
    session = MagicMock()
    session.commit = AsyncMock()

    service = LoanService(session)
    service.members = create_autospec(MemberRepository, instance=True)
    service.loans = create_autospec(LoanRepository, instance=True)
    service.fines = create_autospec(FineRepository, instance=True)
    service.books = create_autospec(BookRepository, instance=True)
    service.copies = create_autospec(CopyRepository, instance=True)
    service.reservations = create_autospec(ReservationRepository, instance=True)

    service.members.get.return_value = Member(
        id=MEMBER_ID, is_active=True, membership_expires_at=None
    )
    service.loans.has_overdue_for_member.return_value = False
    service.loans.has_open_for_title.return_value = False
    service.fines.count_unpaid_for_member.return_value = 0
    service.loans.count_active_for_member.return_value = 0
    service.books.get_detailed.return_value = Book(id=BOOK_ID, title="Rayuela")
    service.reservations.get_expired_pending.return_value = []
    service.reservations.get_pending_for_book.return_value = []
    service.copies.get_available_copy.return_value = available_copy
    # After saving, the service reloads the loan: hand back the one it added.
    service.loans.get_detailed.side_effect = lambda loan_id: session.add.call_args.args[0]
    return service


def reservation_for(member_id: int) -> Reservation:
    return Reservation(book_id=BOOK_ID, member_id=member_id, status=ReservationStatus.PENDING)


async def borrow(service: LoanService):
    return await service.borrow(member_id=MEMBER_ID, book_id=BOOK_ID, loaned_by_id=STAFF_ID)


def assert_nothing_saved(service: LoanService) -> None:
    service.session.add.assert_not_called()
    service.session.commit.assert_not_awaited()


def assert_loan_saved(service: LoanService, loan, copy: BookCopy) -> None:
    today = date.today()
    assert loan.member_id == MEMBER_ID
    assert loan.copy_id == COPY_ID
    assert loan.loaned_by_id == STAFF_ID
    assert loan.loan_date == today
    assert loan.due_date == today + timedelta(days=LOAN_DAYS)
    assert loan.status == LoanStatus.ACTIVE
    assert copy.status == CopyStatus.ON_LOAN
    service.session.add.assert_called_once_with(loan)
    service.session.commit.assert_awaited_once()


async def test_p01_member_does_not_exist(service):
    """Path 1-2-3-25."""
    service.members.get.return_value = None

    with pytest.raises(MemberNotFoundError):
        await borrow(service)

    assert_nothing_saved(service)


async def test_p02_member_has_an_overdue_loan(service):
    """Path 1-2-4-5-6-25."""
    service.loans.has_overdue_for_member.return_value = True

    with pytest.raises(HasOverdueLoansError):
        await borrow(service)

    service.loans.has_overdue_for_member.assert_awaited_once_with(MEMBER_ID, date.today())
    assert_nothing_saved(service)


async def test_p03_member_has_an_unpaid_fine(service):
    """Path 1-2-4-5-7-8-25."""
    service.fines.count_unpaid_for_member.return_value = 1

    with pytest.raises(HasUnpaidFinesError):
        await borrow(service)

    assert_nothing_saved(service)


async def test_p04_member_is_at_the_loan_limit(service):
    """Path 1-2-4-5-7-9-10-11-25."""
    service.loans.count_active_for_member.return_value = LOAN_LIMIT

    with pytest.raises(LoanLimitReachedError):
        await borrow(service)

    assert_nothing_saved(service)


async def test_p05_book_does_not_exist(service):
    """Path 1-2-4-5-7-9-10-12-13-14-25."""
    service.books.get_detailed.return_value = None

    with pytest.raises(BookNotFoundError):
        await borrow(service)

    assert_nothing_saved(service)


async def test_p06_book_is_reserved_for_another_member(service):
    """Path ...13-15-16a-16b-17-25."""
    service.reservations.get_pending_for_book.return_value = [reservation_for(OTHER_MEMBER_ID)]

    with pytest.raises(BusinessRuleError) as error:
        await borrow(service)

    assert error.value.code == "book_reserved"
    assert error.value.status_code == 409
    service.copies.get_available_copy.assert_not_awaited()
    assert_nothing_saved(service)


async def test_p07_nobody_waiting_and_no_copy_available(service):
    """Path ...15-16a-18-19-20-25."""
    service.copies.get_available_copy.return_value = None

    with pytest.raises(NoCopiesAvailableError):
        await borrow(service)

    assert_nothing_saved(service)


async def test_p08_nobody_waiting_and_loan_is_created(service, available_copy):
    """Path ...15-16a-18-19-21-22a-24-25, one loan below the limit."""
    service.loans.count_active_for_member.return_value = LOAN_LIMIT - 1

    loan = await borrow(service)

    assert_loan_saved(service, loan, available_copy)
    service.reservations.get_pending_for_book.assert_awaited_once_with(BOOK_ID, lock=True)


async def test_p09_member_first_in_queue_borrows_and_reservation_is_fulfilled(
    service, available_copy
):
    """Path ...15-16a-16b-18-19-21-22a-22b-23-24-25."""
    own_reservation = reservation_for(MEMBER_ID)
    service.reservations.get_pending_for_book.return_value = [own_reservation]

    loan = await borrow(service)

    assert_loan_saved(service, loan, available_copy)
    assert own_reservation.status == ReservationStatus.FULFILLED


async def test_p10_member_first_in_queue_but_no_copy_available(service):
    """Path ...15-16a-16b-18-19-20-25."""
    own_reservation = reservation_for(MEMBER_ID)
    service.reservations.get_pending_for_book.return_value = [own_reservation]
    service.copies.get_available_copy.return_value = None

    with pytest.raises(NoCopiesAvailableError):
        await borrow(service)

    assert own_reservation.status == ReservationStatus.PENDING
    assert_nothing_saved(service)
