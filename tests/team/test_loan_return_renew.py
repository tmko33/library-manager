"""White-box tests for the rest of LoanService.

Covers returning, renewing, overdue detection and the helper methods, so that
together with test_borrow_paths.py every statement and branch of loan_service.py
is exercised. Repositories and the database session are replaced by fakes.
"""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from app.core.exceptions import (
    BusinessRuleError,
    HasOverdueLoansError,
    InactiveMemberError,
    LoanAlreadyReturnedError,
    LoanLimitReachedError,
    LoanNotFoundError,
    RenewalLimitReachedError,
)
from app.models.book_copy import BookCopy, CopyStatus
from app.models.fine import FineStatus
from app.models.loan import Loan, LoanStatus
from app.models.member import Member
from app.models.reservation import Reservation, ReservationStatus
from app.repositories.fine_repository import FineRepository
from app.repositories.loan_repository import LoanRepository
from app.repositories.member_repository import MemberRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.loan_service import LoanService

LOAN_ID = 4
MEMBER_ID = 1
OTHER_MEMBER_ID = 2
BOOK_ID = 3
COPY_ID = 7

# Expected values come from the documented business rules, not from the code.
LOAN_DAYS = 14
MAX_RENEWALS = 2
HOLD_DAYS = 3


@pytest.fixture
def service() -> LoanService:
    session = MagicMock()
    session.commit = AsyncMock()

    service = LoanService(session)
    service.loans = create_autospec(LoanRepository, instance=True)
    service.members = create_autospec(MemberRepository, instance=True)
    service.fines = create_autospec(FineRepository, instance=True)
    service.reservations = create_autospec(ReservationRepository, instance=True)
    service.fines.get_by_loan.return_value = None
    service.reservations.get_pending_for_book.return_value = []
    return service


def day(offset: int) -> date:
    """Today plus ``offset`` days."""
    return date.today() + timedelta(days=offset)


def stored_loan(
    service: LoanService,
    *,
    due_in: int = 7,
    status: LoanStatus = LoanStatus.ACTIVE,
    returned_at: date | None = None,
    renewals: int = 0,
) -> Loan:
    """Create a loan and make the fake repository return it."""
    loan = Loan(
        id=LOAN_ID,
        member_id=MEMBER_ID,
        copy=BookCopy(id=COPY_ID, book_id=BOOK_ID, status=CopyStatus.ON_LOAN),
        due_date=day(due_in),
        status=status,
        returned_at=returned_at,
        renewals=renewals,
    )
    service.loans.get_detailed.return_value = loan
    return loan


def reservation_for(member_id: int, expires_at: date | None = None) -> Reservation:
    return Reservation(
        book_id=BOOK_ID,
        member_id=member_id,
        status=ReservationStatus.PENDING,
        expires_at=expires_at,
    )


# ---------------------------------------------------------------------- queries


async def test_unknown_loan_is_reported_as_not_found(service):
    service.loans.get_detailed.return_value = None

    with pytest.raises(LoanNotFoundError):
        await service.get_loan(LOAN_ID)


async def test_list_loans_passes_the_filters_and_todays_date(service):
    service.loans.list_paginated.return_value = ([], 0)

    result = await service.list_loans(
        offset=10, limit=5, member_id=MEMBER_ID, status=LoanStatus.ACTIVE, overdue=True
    )

    assert result == ([], 0)
    service.loans.list_paginated.assert_awaited_once_with(
        offset=10,
        limit=5,
        member_id=MEMBER_ID,
        status=LoanStatus.ACTIVE,
        overdue=True,
        today=day(0),
    )


# ------------------------------------------------------------ borrow conditions


async def test_borrow_is_refused_above_the_loan_limit(service):
    """Six loans: detects '>=' being changed to '=='."""
    service.members.get.return_value = Member(
        id=MEMBER_ID, is_active=True, membership_expires_at=None
    )
    service.loans.has_overdue_for_member.return_value = False
    service.fines.count_unpaid_for_member.return_value = 0
    service.loans.count_active_for_member.return_value = 6

    with pytest.raises(LoanLimitReachedError):
        await service.borrow(member_id=MEMBER_ID, book_id=BOOK_ID)


def test_deactivated_account_is_refused():
    member = Member(is_active=False, membership_expires_at=None)

    with pytest.raises(InactiveMemberError, match="deactivated"):
        LoanService._ensure_membership_active(member, day(0))


def test_membership_that_expired_yesterday_is_refused():
    member = Member(is_active=True, membership_expires_at=day(-1))

    with pytest.raises(InactiveMemberError, match="expired"):
        LoanService._ensure_membership_active(member, day(0))


def test_membership_that_expires_today_is_still_accepted():
    member = Member(is_active=True, membership_expires_at=day(0))

    LoanService._ensure_membership_active(member, day(0))


async def test_expired_holds_are_marked_expired(service):
    holds = [reservation_for(MEMBER_ID, day(-1)), reservation_for(OTHER_MEMBER_ID, day(-2))]
    service.reservations.get_expired_pending.return_value = holds

    await service._release_expired_holds(day(0))

    assert [hold.status for hold in holds] == [ReservationStatus.EXPIRED] * 2
    service.reservations.get_expired_pending.assert_awaited_once_with(day(0))


# ----------------------------------------------------------------------- return


@pytest.mark.parametrize(
    ("status", "returned_at"),
    [
        (LoanStatus.RETURNED, None),
        (LoanStatus.ACTIVE, date(2026, 1, 1)),
        (LoanStatus.RETURNED, date(2026, 1, 1)),
    ],
    ids=["status_is_returned", "return_date_is_set", "both"],
)
async def test_a_loan_cannot_be_returned_twice(service, status, returned_at):
    """Each half of the 'or' condition rejects the return on its own."""
    stored_loan(service, status=status, returned_at=returned_at)

    with pytest.raises(LoanAlreadyReturnedError):
        await service.return_loan(LOAN_ID)

    service.session.add.assert_not_called()
    service.session.commit.assert_not_awaited()


@pytest.mark.parametrize("due_in", [1, 0], ids=["one_day_early", "on_the_due_date"])
async def test_return_in_time_creates_no_fine(service, due_in):
    loan = stored_loan(service, due_in=due_in)

    result = await service.return_loan(LOAN_ID)

    assert result is loan
    assert loan.status == LoanStatus.RETURNED
    assert loan.returned_at == day(0)
    assert loan.copy.status == CopyStatus.AVAILABLE
    service.session.add.assert_not_called()
    service.session.commit.assert_awaited_once()


@pytest.mark.parametrize(("days_late", "amount"), [(1, "0.50"), (3, "1.50")])
async def test_late_return_creates_a_pending_fine(service, days_late, amount):
    stored_loan(service, due_in=-days_late)

    await service.return_loan(LOAN_ID)

    service.session.add.assert_called_once()
    fine = service.session.add.call_args.args[0]
    assert fine.loan_id == LOAN_ID
    assert fine.amount == Decimal(amount)
    assert fine.reason == f"{days_late} day(s) overdue"
    assert fine.status == FineStatus.PENDING
    service.fines.get_by_loan.assert_awaited_once_with(LOAN_ID)


async def test_late_return_does_not_create_a_second_fine(service):
    stored_loan(service, due_in=-3)
    service.fines.get_by_loan.return_value = object()

    await service.return_loan(LOAN_ID)

    service.session.add.assert_not_called()
    service.session.commit.assert_awaited_once()


async def test_return_starts_the_hold_for_the_first_person_waiting(service):
    stored_loan(service)
    first = reservation_for(OTHER_MEMBER_ID)
    second = reservation_for(MEMBER_ID)
    service.reservations.get_pending_for_book.return_value = [first, second]

    await service.return_loan(LOAN_ID)

    assert first.expires_at == day(HOLD_DAYS)
    assert second.expires_at is None
    service.reservations.get_pending_for_book.assert_awaited_once_with(BOOK_ID)


async def test_return_does_not_restart_a_hold_that_has_a_date(service):
    stored_loan(service)
    first = reservation_for(OTHER_MEMBER_ID, expires_at=day(1))
    service.reservations.get_pending_for_book.return_value = [first]

    await service.return_loan(LOAN_ID)

    assert first.expires_at == day(1)


# ------------------------------------------------------------------------ renew


def assert_not_renewed(service: LoanService, loan: Loan, due_date: date, renewals: int) -> None:
    assert loan.due_date == due_date
    assert loan.renewals == renewals
    service.session.commit.assert_not_awaited()


async def test_a_returned_loan_cannot_be_renewed(service):
    loan = stored_loan(service, status=LoanStatus.RETURNED)

    with pytest.raises(LoanAlreadyReturnedError):
        await service.renew_loan(LOAN_ID)

    assert_not_renewed(service, loan, day(7), 0)


async def test_renewal_is_refused_at_the_renewal_limit(service):
    loan = stored_loan(service, renewals=MAX_RENEWALS)

    with pytest.raises(RenewalLimitReachedError):
        await service.renew_loan(LOAN_ID)

    assert_not_renewed(service, loan, day(7), MAX_RENEWALS)


async def test_a_loan_one_day_overdue_cannot_be_renewed(service):
    loan = stored_loan(service, due_in=-1)

    with pytest.raises(HasOverdueLoansError):
        await service.renew_loan(LOAN_ID)

    assert_not_renewed(service, loan, day(-1), 0)


async def test_renewal_is_refused_when_another_member_is_waiting(service):
    loan = stored_loan(service)
    service.reservations.get_pending_for_book.return_value = [reservation_for(OTHER_MEMBER_ID)]

    with pytest.raises(BusinessRuleError) as error:
        await service.renew_loan(LOAN_ID)

    assert error.value.code == "book_reserved"
    assert error.value.status_code == 409
    assert_not_renewed(service, loan, day(7), 0)


@pytest.mark.parametrize(
    ("due_in", "renewals"),
    [(0, 0), (7, MAX_RENEWALS - 1)],
    ids=["due_today", "last_allowed_renewal"],
)
async def test_allowed_renewal_extends_the_due_date(service, due_in, renewals):
    loan = stored_loan(service, due_in=due_in, renewals=renewals)

    result = await service.renew_loan(LOAN_ID)

    assert result is loan
    assert loan.due_date == day(LOAN_DAYS)
    assert loan.renewals == renewals + 1
    service.session.commit.assert_awaited_once()
    service.reservations.get_pending_for_book.assert_awaited_once_with(BOOK_ID)


async def test_own_reservation_does_not_block_renewal(service):
    loan = stored_loan(service)
    service.reservations.get_pending_for_book.return_value = [reservation_for(MEMBER_ID)]

    await service.renew_loan(LOAN_ID)

    assert loan.renewals == 1


# ------------------------------------------------------------ overdue detection


async def test_refresh_with_nothing_overdue_saves_nothing(service):
    service.loans.get_overdue_active.return_value = []

    assert await service.refresh_overdue() == 0

    service.session.commit.assert_not_awaited()


async def test_refresh_flags_every_overdue_loan(service):
    loans = [Loan(status=LoanStatus.ACTIVE), Loan(status=LoanStatus.ACTIVE)]
    service.loans.get_overdue_active.return_value = loans

    assert await service.refresh_overdue() == 2

    assert [loan.status for loan in loans] == [LoanStatus.OVERDUE] * 2
    service.loans.get_overdue_active.assert_awaited_once_with(day(0))
    service.session.commit.assert_awaited_once()
