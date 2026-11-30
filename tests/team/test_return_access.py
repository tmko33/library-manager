"""FR12: who may record the return of a loan.

Expected behaviour comes from the project documentation. ADR 0004: members manage
their own loans. API walkthrough, section 6: a member returns their own loan.

The tests call the return route itself, because the ownership check is in the
route and not in the service. The service is replaced by a fake, so no database
is needed.
"""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock, create_autospec

import pytest

from app.api.v1.routers import loans as loan_routes
from app.core.exceptions import ForbiddenError
from app.models.loan import Loan, LoanStatus
from app.models.member import Member, MemberRole
from app.services.loan_service import LoanService

LOAN_ID = 11
OWNER_ID = 1
OTHER_ID = 2


def loan_of_the_owner(status: LoanStatus = LoanStatus.ACTIVE) -> Loan:
    today = date.today()
    return Loan(
        id=LOAN_ID,
        copy_id=7,
        member_id=OWNER_ID,
        loan_date=today,
        due_date=today + timedelta(days=14),
        returned_at=today if status == LoanStatus.RETURNED else None,
        status=status,
        renewals=0,
        created_at=datetime.now(UTC),
    )


@pytest.fixture
def service(monkeypatch: pytest.MonkeyPatch) -> LoanService:
    """The fake LoanService that the route will use."""
    fake = create_autospec(LoanService, instance=True)
    fake.get_loan.return_value = loan_of_the_owner()
    fake.return_loan.return_value = loan_of_the_owner(LoanStatus.RETURNED)
    monkeypatch.setattr(loan_routes, "LoanService", lambda session: fake)
    return fake


async def return_as(member_id: int, role: MemberRole):
    current = Member(id=member_id, role=role)
    return await loan_routes.return_loan(LOAN_ID, session=MagicMock(), current=current)


async def test_a_member_can_return_their_own_loan(service):
    result = await return_as(OWNER_ID, MemberRole.MEMBER)

    assert result.id == LOAN_ID
    assert result.status == LoanStatus.RETURNED
    service.return_loan.assert_awaited_once_with(LOAN_ID, returned_by_id=OWNER_ID)


async def test_a_member_cannot_return_another_members_loan(service):
    with pytest.raises(ForbiddenError) as error:
        await return_as(OTHER_ID, MemberRole.MEMBER)

    assert error.value.status_code == 403
    service.return_loan.assert_not_awaited()


@pytest.mark.parametrize("role", [MemberRole.LIBRARIAN, MemberRole.ADMIN])
async def test_staff_can_return_any_loan(service, role):
    result = await return_as(OTHER_ID, role)

    assert result.status == LoanStatus.RETURNED
    service.return_loan.assert_awaited_once_with(LOAN_ID, returned_by_id=OTHER_ID)
