"""White-box tests for FineService and ReservationService.

Repositories and the database session are replaced by fakes, so each test
controls the outcome of every decision directly.
"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from app.core.exceptions import (
    BookNotFoundError,
    BusinessRuleError,
    ConflictError,
    FineNotFoundError,
    InactiveMemberError,
    MemberNotFoundError,
    ReservationLimitReachedError,
    ReservationNotFoundError,
)
from app.models.book import Book
from app.models.book_copy import BookCopy, CopyStatus
from app.models.fine import Fine, FineStatus
from app.models.member import Member
from app.models.reservation import Reservation, ReservationStatus
from app.repositories.book_repository import BookRepository
from app.repositories.fine_repository import FineRepository
from app.repositories.member_repository import MemberRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.fine_service import FineService
from app.services.reservation_service import ReservationService

FINE_ID = 1
MEMBER_ID = 1
BOOK_ID = 3
RESERVATION_ID = 5

# Expected values come from the documented business rules, not from the code.
RESERVATION_LIMIT = 3
HOLD_DAYS = 3


def day(offset: int) -> date:
    """Today plus ``offset`` days."""
    return date.today() + timedelta(days=offset)


def fake_session() -> MagicMock:
    session = MagicMock()
    session.commit = AsyncMock()
    return session


# ------------------------------------------------------------------------ fines


@pytest.fixture
def fines() -> FineService:
    service = FineService(fake_session())
    service.fines = create_autospec(FineRepository, instance=True)
    return service


def stored_fine(service: FineService, status: FineStatus = FineStatus.PENDING) -> Fine:
    fine = Fine(id=FINE_ID, status=status, paid_at=None)
    service.fines.get_detailed.return_value = fine
    return fine


async def test_unknown_fine_is_reported_as_not_found(fines):
    fines.fines.get_detailed.return_value = None

    with pytest.raises(FineNotFoundError):
        await fines.get_fine(FINE_ID)


async def test_list_fines_passes_the_filters(fines):
    fines.fines.list_paginated.return_value = ([], 0)

    result = await fines.list_fines(offset=10, limit=5, member_id=MEMBER_ID, status=FineStatus.PAID)

    assert result == ([], 0)
    fines.fines.list_paginated.assert_awaited_once_with(
        offset=10, limit=5, member_id=MEMBER_ID, status=FineStatus.PAID
    )


async def test_paying_a_pending_fine_marks_it_paid_today(fines):
    fine = stored_fine(fines)

    result = await fines.pay_fine(FINE_ID)

    assert result is fine
    assert fine.status == FineStatus.PAID
    assert fine.paid_at == day(0)
    fines.session.commit.assert_awaited_once()


async def test_waiving_a_pending_fine_marks_it_waived(fines):
    fine = stored_fine(fines)

    result = await fines.waive_fine(FINE_ID)

    assert result is fine
    assert fine.status == FineStatus.WAIVED
    assert fine.paid_at is None
    fines.session.commit.assert_awaited_once()


@pytest.mark.parametrize("action", ["pay_fine", "waive_fine"])
@pytest.mark.parametrize("status", [FineStatus.PAID, FineStatus.WAIVED])
async def test_only_a_pending_fine_can_be_paid_or_waived(fines, action, status):
    fine = stored_fine(fines, status)

    with pytest.raises(BusinessRuleError) as error:
        await getattr(fines, action)(FINE_ID)

    assert error.value.code == "fine_not_pending"
    assert error.value.status_code == 409
    assert fine.status == status
    fines.session.commit.assert_not_awaited()


# ----------------------------------------------------------------- reservations


@pytest.fixture
def reservations() -> ReservationService:
    """A ReservationService in which, by default, a reservation is allowed."""
    service = ReservationService(fake_session())
    service.reservations = create_autospec(ReservationRepository, instance=True)
    service.books = create_autospec(BookRepository, instance=True)
    service.members = create_autospec(MemberRepository, instance=True)

    service.members.get.return_value = Member(
        id=MEMBER_ID, is_active=True, membership_expires_at=None
    )
    service.books.get_detailed.return_value = book_with(CopyStatus.ON_LOAN)
    service.reservations.get_pending_for_member.return_value = None
    service.reservations.count_pending_for_member.return_value = 0
    return service


def book_with(*statuses: CopyStatus) -> Book:
    return Book(id=BOOK_ID, title="Rayuela", copies=[BookCopy(status=s) for s in statuses])


def stored_reservation(
    service: ReservationService, status: ReservationStatus = ReservationStatus.PENDING
) -> Reservation:
    reservation = Reservation(id=RESERVATION_ID, status=status)
    service.reservations.get_detailed.return_value = reservation
    return reservation


def return_the_added_reservation(service: ReservationService) -> None:
    """After saving, the service reloads the reservation: hand back the added one."""
    service.reservations.get_detailed.side_effect = lambda _id: (
        service.reservations.add.await_args.args[0]
    )


async def reserve(service: ReservationService) -> Reservation:
    return await service.create_reservation(member_id=MEMBER_ID, book_id=BOOK_ID)


def assert_nothing_reserved(service: ReservationService) -> None:
    service.reservations.add.assert_not_awaited()
    service.session.commit.assert_not_awaited()


async def test_unknown_reservation_is_reported_as_not_found(reservations):
    reservations.reservations.get_detailed.return_value = None

    with pytest.raises(ReservationNotFoundError):
        await reservations.get_reservation(RESERVATION_ID)


async def test_list_reservations_passes_the_filters(reservations):
    reservations.reservations.list_paginated.return_value = ([], 0)

    result = await reservations.list_reservations(
        offset=10,
        limit=5,
        member_id=MEMBER_ID,
        book_id=BOOK_ID,
        status=ReservationStatus.PENDING,
    )

    assert result == ([], 0)
    reservations.reservations.list_paginated.assert_awaited_once_with(
        offset=10,
        limit=5,
        member_id=MEMBER_ID,
        book_id=BOOK_ID,
        status=ReservationStatus.PENDING,
    )


async def test_unknown_member_cannot_reserve(reservations):
    reservations.members.get.return_value = None

    with pytest.raises(MemberNotFoundError):
        await reserve(reservations)

    assert_nothing_reserved(reservations)


# All combinations of: not active (A), expiry date set (B), date before today (C).
# C has no value when there is no date, which leaves 6 feasible rows.
@pytest.mark.parametrize(
    ("is_active", "expires_in", "allowed"),
    [
        (True, None, True),
        (True, 0, True),
        (True, -1, False),
        (False, None, False),
        (False, 0, False),
        (False, -1, False),
    ],
    ids=["FF-", "FTF", "FTT", "TF-", "TTF", "TTT"],
)
async def test_only_an_active_membership_can_reserve(reservations, is_active, expires_in, allowed):
    expires_at = None if expires_in is None else day(expires_in)
    reservations.members.get.return_value = Member(
        id=MEMBER_ID, is_active=is_active, membership_expires_at=expires_at
    )
    return_the_added_reservation(reservations)

    if allowed:
        await reserve(reservations)
        reservations.session.commit.assert_awaited_once()
    else:
        with pytest.raises(InactiveMemberError):
            await reserve(reservations)
        assert_nothing_reserved(reservations)


async def test_unknown_book_cannot_be_reserved(reservations):
    reservations.books.get_detailed.return_value = None

    with pytest.raises(BookNotFoundError):
        await reserve(reservations)

    assert_nothing_reserved(reservations)


async def test_the_same_book_cannot_be_reserved_twice(reservations):
    reservations.reservations.get_pending_for_member.return_value = Reservation()

    with pytest.raises(ConflictError):
        await reserve(reservations)

    reservations.reservations.get_pending_for_member.assert_awaited_once_with(MEMBER_ID, BOOK_ID)
    assert_nothing_reserved(reservations)


@pytest.mark.parametrize("pending", [RESERVATION_LIMIT, RESERVATION_LIMIT + 1])
async def test_reservation_is_refused_at_or_above_the_limit(reservations, pending):
    reservations.reservations.count_pending_for_member.return_value = pending

    with pytest.raises(ReservationLimitReachedError):
        await reserve(reservations)

    assert_nothing_reserved(reservations)


async def test_a_book_with_an_available_copy_cannot_be_reserved(reservations):
    reservations.books.get_detailed.return_value = book_with(CopyStatus.AVAILABLE)

    with pytest.raises(BusinessRuleError) as error:
        await reserve(reservations)

    assert error.value.code == "book_available"
    assert error.value.status_code == 409
    assert_nothing_reserved(reservations)


@pytest.mark.parametrize(
    "statuses", [(), (CopyStatus.ON_LOAN,)], ids=["no_copies", "only_copy_on_loan"]
)
async def test_reservation_is_created_one_below_the_limit(reservations, statuses):
    reservations.books.get_detailed.return_value = book_with(*statuses)
    reservations.reservations.count_pending_for_member.return_value = RESERVATION_LIMIT - 1
    return_the_added_reservation(reservations)

    reservation = await reserve(reservations)

    assert reservation.member_id == MEMBER_ID
    assert reservation.book_id == BOOK_ID
    assert reservation.status == ReservationStatus.PENDING
    reservations.reservations.add.assert_awaited_once_with(reservation)
    reservations.session.commit.assert_awaited_once()


async def test_cancelling_a_pending_reservation(reservations):
    reservation = stored_reservation(reservations)

    result = await reservations.cancel_reservation(RESERVATION_ID)

    assert result is reservation
    assert reservation.status == ReservationStatus.CANCELLED
    reservations.session.commit.assert_awaited_once()


@pytest.mark.parametrize(
    "status",
    [ReservationStatus.FULFILLED, ReservationStatus.CANCELLED, ReservationStatus.EXPIRED],
)
async def test_only_a_pending_reservation_can_be_cancelled(reservations, status):
    reservation = stored_reservation(reservations, status)

    with pytest.raises(BusinessRuleError) as error:
        await reservations.cancel_reservation(RESERVATION_ID)

    assert error.value.code == "reservation_not_pending"
    assert error.value.status_code == 409
    assert reservation.status == status
    reservations.session.commit.assert_not_awaited()


async def test_expiring_with_nothing_stale_saves_nothing(reservations):
    reservations.reservations.get_expired_pending.return_value = []

    assert await reservations.expire_stale() == 0

    reservations.reservations.get_expired_pending.assert_awaited_once_with(day(0))
    reservations.session.commit.assert_not_awaited()


async def test_stale_holds_are_expired_for_the_given_date(reservations):
    holds = [Reservation(status=ReservationStatus.PENDING) for _ in range(2)]
    reservations.reservations.get_expired_pending.return_value = holds

    assert await reservations.expire_stale(day(5)) == 2

    assert [hold.status for hold in holds] == [ReservationStatus.EXPIRED] * 2
    reservations.reservations.get_expired_pending.assert_awaited_once_with(day(5))
    reservations.session.commit.assert_awaited_once()


@pytest.mark.parametrize("given", [None, date(2026, 1, 1)], ids=["today", "given_date"])
def test_hold_window_ends_three_days_after_the_reference_date(given):
    expected = (given or day(0)) + timedelta(days=HOLD_DAYS)

    assert ReservationService.hold_window_start(given) == expected
