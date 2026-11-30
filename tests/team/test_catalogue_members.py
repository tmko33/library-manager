"""White-box tests for the remaining services.

Authentication, members, countries, branches, copies, books, authors and
publishers. Repositories and the database session are replaced by fakes.
"""

from unittest.mock import AsyncMock, MagicMock, create_autospec

import pytest

from app.core.config import settings
from app.core.exceptions import (
    AuthorNotFoundError,
    BookNotFoundError,
    BranchNotFoundError,
    BusinessRuleError,
    ConflictError,
    CopyNotFoundError,
    CountryNotFoundError,
    DuplicateEmailError,
    DuplicateInventoryCodeError,
    DuplicateISBNError,
    InactiveMemberError,
    InvalidCredentialsError,
    MemberNotFoundError,
    PublisherNotFoundError,
)
from app.core.security import decode_access_token, hash_password, verify_password
from app.models.author import Author
from app.models.book import Book
from app.models.book_copy import BookCopy, CopyStatus
from app.models.branch import Branch
from app.models.country import Country
from app.models.member import Member, MemberRole
from app.models.publisher import Publisher
from app.repositories.author_repository import AuthorRepository
from app.repositories.book_repository import BookRepository
from app.repositories.branch_repository import BranchRepository
from app.repositories.copy_repository import CopyRepository
from app.repositories.country_repository import CountryRepository
from app.repositories.member_repository import MemberRepository
from app.repositories.publisher_repository import PublisherRepository
from app.schemas.author import AuthorCreate, AuthorUpdate
from app.schemas.book import BookCreate, BookUpdate
from app.schemas.branch import BranchCreate, BranchUpdate
from app.schemas.copy import CopyCreate, CopyUpdate
from app.schemas.country import CountryCreate, CountryUpdate
from app.schemas.member import MemberCreate, MemberUpdate
from app.schemas.publisher import PublisherCreate, PublisherUpdate
from app.services.auth_service import AuthService
from app.services.book_service import BookService
from app.services.branch_service import BranchService
from app.services.copy_service import CopyService
from app.services.country_service import CountryService
from app.services.member_service import MemberService
from app.services.reference_service import AuthorService, PublisherService

PASSWORD = "password123"
EMAIL = "ana@library.dev"
ISBN = "9780000000001"
OTHER_ISBN = "9780000000002"


def make(service_class, **repositories):
    """Build a service whose session and repositories are fakes."""
    session = MagicMock()
    session.commit = AsyncMock()
    service = service_class(session)
    for name, repository_class in repositories.items():
        setattr(service, name, create_autospec(repository_class, instance=True))
    return service


def return_what_was_added(repository) -> None:
    """After saving, a service reloads the record: hand back the added one."""
    repository.get_detailed.side_effect = lambda _id: repository.add.await_args.args[0]


def assert_saved(service) -> None:
    service.session.commit.assert_awaited_once()


def assert_not_saved(service) -> None:
    service.session.commit.assert_not_awaited()


# --------------------------------------------------------------- authentication


@pytest.fixture
def auth() -> AuthService:
    return make(AuthService, members=MemberRepository, member_service=MemberService)


@pytest.fixture(scope="module")
def password_hash() -> str:
    return hash_password(PASSWORD)


def account(password_hash: str, *, is_active: bool = True) -> Member:
    return Member(
        id=1,
        email=EMAIL,
        hashed_password=password_hash,
        role=MemberRole.MEMBER,
        is_active=is_active,
    )


def new_member(**changes) -> MemberCreate:
    data = {"email": EMAIL, "full_name": "Ana Torres", "password": PASSWORD}
    return MemberCreate(**(data | changes))


async def test_public_registration_always_creates_a_plain_member(auth):
    data = new_member(role=MemberRole.ADMIN)

    await auth.register(data)

    auth.member_service.create_member.assert_awaited_once_with(data, forced_role=MemberRole.MEMBER)


async def test_correct_credentials_are_accepted(auth, password_hash):
    member = account(password_hash)
    auth.members.get_by_email.return_value = member

    assert await auth.authenticate(EMAIL, PASSWORD) is member


async def test_unknown_email_is_rejected(auth):
    auth.members.get_by_email.return_value = None

    with pytest.raises(InvalidCredentialsError):
        await auth.authenticate(EMAIL, PASSWORD)


async def test_wrong_password_is_rejected(auth, password_hash):
    auth.members.get_by_email.return_value = account(password_hash)

    with pytest.raises(InvalidCredentialsError):
        await auth.authenticate(EMAIL, "wrong-password")


async def test_deactivated_account_cannot_sign_in(auth, password_hash):
    auth.members.get_by_email.return_value = account(password_hash, is_active=False)

    with pytest.raises(InactiveMemberError):
        await auth.authenticate(EMAIL, PASSWORD)


def test_issued_token_identifies_the_member(auth, password_hash):
    token = auth.issue_token(account(password_hash))

    claims = decode_access_token(token.access_token)
    assert claims["sub"] == "1"
    assert claims["role"] == "member"
    assert claims["email"] == EMAIL
    assert token.expires_in == settings.access_token_expire_minutes * 60


# ---------------------------------------------------------------------- members


@pytest.fixture
def members() -> MemberService:
    service = make(MemberService, members=MemberRepository)
    service.members.get_by_email.return_value = None
    service.members.get.return_value = Member(
        id=1, email=EMAIL, full_name="Ana Torres", is_active=True
    )
    return service


async def test_list_members_passes_the_filters(members):
    members.members.list_paginated.return_value = ([], 0)

    assert await members.list_members(offset=1, limit=2, q="ana", is_active=True) == ([], 0)

    members.members.list_paginated.assert_awaited_once_with(
        offset=1, limit=2, q="ana", is_active=True
    )


async def test_unknown_member_is_reported_as_not_found(members):
    members.members.get.return_value = None

    with pytest.raises(MemberNotFoundError):
        await members.get_member(99)


async def test_duplicate_email_cannot_be_registered(members):
    members.members.get_by_email.return_value = Member()

    with pytest.raises(DuplicateEmailError):
        await members.create_member(new_member())

    members.members.add.assert_not_awaited()
    assert_not_saved(members)


@pytest.mark.parametrize(
    ("forced_role", "expected"),
    [(None, MemberRole.LIBRARIAN), (MemberRole.MEMBER, MemberRole.MEMBER)],
    ids=["requested_role", "forced_role"],
)
async def test_new_member_is_stored_with_a_hashed_password(members, forced_role, expected):
    member = await members.create_member(
        new_member(role=MemberRole.LIBRARIAN), forced_role=forced_role
    )

    assert member.role == expected
    assert member.hashed_password != PASSWORD
    assert verify_password(PASSWORD, member.hashed_password)
    members.members.add.assert_awaited_once_with(member)
    assert_saved(members)


async def test_changing_to_a_used_email_is_refused(members):
    members.members.get_by_email.return_value = Member()

    with pytest.raises(DuplicateEmailError):
        await members.update_member(1, MemberUpdate(email="other@library.dev"))

    assert_not_saved(members)


async def test_changing_to_a_free_email_is_saved(members):
    member = await members.update_member(1, MemberUpdate(email="new@library.dev"))

    assert member.email == "new@library.dev"
    members.members.get_by_email.assert_awaited_once_with("new@library.dev")
    assert_saved(members)


@pytest.mark.parametrize(
    "changes",
    [{"email": "ANA@library.dev"}, {"full_name": "Ana Maria"}],
    ids=["same_email_other_case", "email_not_sent"],
)
async def test_update_without_a_new_email_skips_the_duplicate_check(members, changes):
    member = await members.update_member(1, MemberUpdate(**changes))

    for field, value in changes.items():
        assert getattr(member, field) == value
    members.members.get_by_email.assert_not_awaited()
    assert_saved(members)


async def test_deactivating_a_member(members):
    member = await members.deactivate_member(1)

    assert member.is_active is False
    assert_saved(members)


# -------------------------------------------------------------------- countries


@pytest.fixture
def countries() -> CountryService:
    service = make(CountryService, countries=CountryRepository)
    service.countries.get_by_name.return_value = None
    service.countries.get.return_value = Country(id=1, name="Chile", iso_code="CL")
    return service


async def test_list_countries(countries):
    countries.countries.list_paginated.return_value = ([], 0)

    assert await countries.list_countries(offset=1, limit=2, q="ch") == ([], 0)

    countries.countries.list_paginated.assert_awaited_once_with(offset=1, limit=2, q="ch")


async def test_unknown_country_is_reported_as_not_found(countries):
    countries.countries.get.return_value = None

    with pytest.raises(CountryNotFoundError):
        await countries.get_country(99)


async def test_country_names_are_unique(countries):
    countries.countries.get_by_name.return_value = Country()

    with pytest.raises(ConflictError):
        await countries.create_country(CountryCreate(name="Chile"))

    assert_not_saved(countries)


async def test_creating_a_country(countries):
    country = await countries.create_country(CountryCreate(name="Peru", iso_code="PE"))

    assert (country.name, country.iso_code) == ("Peru", "PE")
    countries.countries.add.assert_awaited_once_with(country)
    assert_saved(countries)


async def test_renaming_a_country_to_a_used_name_is_refused(countries):
    countries.countries.get_by_name.return_value = Country()

    with pytest.raises(ConflictError):
        await countries.update_country(1, CountryUpdate(name="Peru"))

    assert_not_saved(countries)


@pytest.mark.parametrize(
    "changes",
    [{"name": "Peru"}, {"name": "Chile"}, {"iso_code": "CH"}],
    ids=["free_name", "same_name", "name_not_sent"],
)
async def test_allowed_country_updates(countries, changes):
    country = await countries.update_country(1, CountryUpdate(**changes))

    for field, value in changes.items():
        assert getattr(country, field) == value
    assert_saved(countries)


async def test_deleting_a_country(countries):
    await countries.delete_country(1)

    countries.countries.delete.assert_awaited_once_with(countries.countries.get.return_value)
    assert_saved(countries)


# --------------------------------------------------------------------- branches


@pytest.fixture
def branches() -> BranchService:
    service = make(
        BranchService,
        branches=BranchRepository,
        countries=CountryRepository,
        copies=CopyRepository,
    )
    service.branches.get_by_name.return_value = None
    service.branches.get_detailed.return_value = Branch(id=1, name="Central", city="Bogota")
    service.countries.get.return_value = Country(id=1, name="Chile")
    service.copies.count_by_branch.return_value = 0
    return service


def new_branch(**changes) -> BranchCreate:
    data = {"name": "North", "address": "Street 1", "city": "Bogota"}
    return BranchCreate(**(data | changes))


async def test_list_branches(branches):
    branches.branches.list_paginated.return_value = ([], 0)

    result = await branches.list_branches(offset=1, limit=2, q="n", city="Bogota", is_active=True)

    assert result == ([], 0)
    branches.branches.list_paginated.assert_awaited_once_with(
        offset=1, limit=2, q="n", city="Bogota", is_active=True
    )


async def test_unknown_branch_is_reported_as_not_found(branches):
    branches.branches.get_detailed.return_value = None

    with pytest.raises(BranchNotFoundError):
        await branches.get_branch(99)


async def test_branch_names_are_unique(branches):
    branches.branches.get_by_name.return_value = Branch()

    with pytest.raises(ConflictError):
        await branches.create_branch(new_branch())

    assert_not_saved(branches)


async def test_branch_cannot_use_an_unknown_country(branches):
    branches.countries.get.return_value = None

    with pytest.raises(CountryNotFoundError):
        await branches.create_branch(new_branch(country_id=99))

    assert_not_saved(branches)


@pytest.mark.parametrize("country_id", [None, 1])
async def test_creating_a_branch(branches, country_id):
    return_what_was_added(branches.branches)

    branch = await branches.create_branch(new_branch(country_id=country_id))

    assert (branch.name, branch.country_id) == ("North", country_id)
    assert_saved(branches)


async def test_renaming_a_branch_to_a_used_name_is_refused(branches):
    branches.branches.get_by_name.return_value = Branch()

    with pytest.raises(ConflictError):
        await branches.update_branch(1, BranchUpdate(name="North"))

    assert_not_saved(branches)


async def test_moving_a_branch_to_an_unknown_country_is_refused(branches):
    branches.countries.get.return_value = None

    with pytest.raises(CountryNotFoundError):
        await branches.update_branch(1, BranchUpdate(country_id=99))

    assert_not_saved(branches)


@pytest.mark.parametrize(
    "changes",
    [{"name": "North"}, {"name": "Central"}, {"city": "Cali"}, {"country_id": 1}],
    ids=["free_name", "same_name", "name_not_sent", "known_country"],
)
async def test_allowed_branch_updates(branches, changes):
    branch = await branches.update_branch(1, BranchUpdate(**changes))

    for field, value in changes.items():
        assert getattr(branch, field) == value
    assert_saved(branches)


async def test_branch_with_copies_cannot_be_deleted(branches):
    branches.copies.count_by_branch.return_value = 1

    with pytest.raises(ConflictError) as error:
        await branches.delete_branch(1)

    assert error.value.code == "branch_has_copies"
    branches.branches.delete.assert_not_awaited()
    assert_not_saved(branches)


async def test_deleting_an_empty_branch(branches):
    await branches.delete_branch(1)

    branches.branches.delete.assert_awaited_once()
    assert_saved(branches)


# ----------------------------------------------------------------------- copies


@pytest.fixture
def copies() -> CopyService:
    service = make(
        CopyService, copies=CopyRepository, books=BookRepository, branches=BranchRepository
    )
    service.books.get.return_value = Book(id=1)
    service.branches.get.return_value = Branch(id=1)
    service.copies.get_by_inventory_code.return_value = None
    service.copies.has_active_loan.return_value = False
    service.copies.get_detailed.return_value = BookCopy(
        id=7, branch_id=1, status=CopyStatus.ON_LOAN
    )
    return service


NEW_COPY = CopyCreate(book_id=1, branch_id=1, inventory_code="BC-0100")


async def test_list_copies(copies):
    copies.copies.list_paginated.return_value = ([], 0)

    result = await copies.list_copies(
        offset=1, limit=2, book_id=3, branch_id=4, status=CopyStatus.LOST
    )

    assert result == ([], 0)
    copies.copies.list_paginated.assert_awaited_once_with(
        offset=1, limit=2, book_id=3, branch_id=4, status=CopyStatus.LOST
    )


async def test_unknown_copy_is_reported_as_not_found(copies):
    copies.copies.get_detailed.return_value = None

    with pytest.raises(CopyNotFoundError):
        await copies.get_copy(99)


async def test_copy_needs_an_existing_book(copies):
    copies.books.get.return_value = None

    with pytest.raises(BookNotFoundError):
        await copies.create_copy(NEW_COPY)

    assert_not_saved(copies)


async def test_copy_needs_an_existing_branch(copies):
    copies.branches.get.return_value = None

    with pytest.raises(BranchNotFoundError):
        await copies.create_copy(NEW_COPY)

    assert_not_saved(copies)


async def test_inventory_codes_are_unique(copies):
    copies.copies.get_by_inventory_code.return_value = BookCopy()

    with pytest.raises(DuplicateInventoryCodeError):
        await copies.create_copy(NEW_COPY)

    assert_not_saved(copies)


async def test_creating_a_copy(copies):
    return_what_was_added(copies.copies)

    copy = await copies.create_copy(NEW_COPY)

    assert (copy.book_id, copy.branch_id, copy.inventory_code) == (1, 1, "BC-0100")
    assert_saved(copies)


async def test_copy_on_loan_cannot_be_marked_available(copies):
    copies.copies.has_active_loan.return_value = True

    with pytest.raises(BusinessRuleError) as error:
        await copies.update_copy(7, CopyUpdate(status=CopyStatus.AVAILABLE))

    assert error.value.code == "copy_on_loan"
    assert error.value.status_code == 409
    assert_not_saved(copies)


async def test_copy_cannot_move_to_an_unknown_branch(copies):
    copies.branches.get.return_value = None

    with pytest.raises(BranchNotFoundError):
        await copies.update_copy(7, CopyUpdate(branch_id=99))

    assert_not_saved(copies)


@pytest.mark.parametrize(
    "changes",
    [
        {"status": CopyStatus.AVAILABLE},
        {"status": CopyStatus.MAINTENANCE},
        {"branch_id": 2},
    ],
    ids=["available_when_free", "other_status", "known_branch"],
)
async def test_allowed_copy_updates(copies, changes):
    copy = await copies.update_copy(7, CopyUpdate(**changes))

    for field, value in changes.items():
        assert getattr(copy, field) == value
    assert_saved(copies)


async def test_copy_on_loan_cannot_be_deleted(copies):
    copies.copies.has_active_loan.return_value = True

    with pytest.raises(BusinessRuleError) as error:
        await copies.delete_copy(7)

    assert error.value.code == "copy_on_loan"
    copies.copies.delete.assert_not_awaited()
    assert_not_saved(copies)


async def test_deleting_a_free_copy(copies):
    await copies.delete_copy(7)

    copies.copies.delete.assert_awaited_once()
    assert_saved(copies)


# ------------------------------------------------------------------------ books


@pytest.fixture
def books() -> BookService:
    service = make(
        BookService,
        books=BookRepository,
        authors=AuthorRepository,
        publishers=PublisherRepository,
        copies=CopyRepository,
    )
    service.books.get_by_isbn.return_value = None
    service.books.get_detailed.return_value = Book(
        id=3, isbn=ISBN, title="Rayuela", copies=[BookCopy(id=7)]
    )
    service.publishers.get.return_value = Publisher(id=1, name="Anagrama")
    service.copies.has_active_loan.return_value = False
    service.authors.get_many.return_value = [Author(id=1, name="One"), Author(id=2, name="Two")]
    return service


@pytest.mark.parametrize(("order", "expected"), [("desc", "desc"), ("sideways", "asc")])
async def test_list_books_only_accepts_known_sort_orders(books, order, expected):
    books.books.list_paginated.return_value = ([], 0)

    assert await books.list_books(offset=1, limit=2, order=order) == ([], 0)

    assert books.books.list_paginated.await_args.kwargs["order"] == expected


async def test_unknown_book_is_reported_as_not_found(books):
    books.books.get_detailed.return_value = None

    with pytest.raises(BookNotFoundError):
        await books.get_book(99)


async def test_isbn_must_be_unique_for_a_new_book(books):
    books.books.get_by_isbn.return_value = Book(id=4)

    with pytest.raises(DuplicateISBNError):
        await books.create_book(BookCreate(isbn=ISBN, title="Copy"))

    assert_not_saved(books)


async def test_new_book_needs_an_existing_publisher(books):
    books.publishers.get.return_value = None

    with pytest.raises(PublisherNotFoundError):
        await books.create_book(BookCreate(isbn=ISBN, title="New", publisher_id=99))

    assert_not_saved(books)


async def test_new_book_needs_existing_authors(books):
    with pytest.raises(AuthorNotFoundError, match="99"):
        await books.create_book(BookCreate(isbn=ISBN, title="New", author_ids=[1, 99]))

    assert_not_saved(books)


async def test_creating_a_book_ignores_repeated_author_ids(books):
    return_what_was_added(books.books)

    book = await books.create_book(BookCreate(isbn=ISBN, title="New", author_ids=[1, 1, 2]))

    assert [author.id for author in book.authors] == [1, 2]
    books.authors.get_many.assert_awaited_once_with([1, 2])
    assert_saved(books)


async def test_isbn_of_another_book_cannot_be_taken(books):
    books.books.get_by_isbn.return_value = Book(id=4)

    with pytest.raises(DuplicateISBNError):
        await books.update_book(3, BookUpdate(isbn=OTHER_ISBN))

    assert_not_saved(books)


async def test_updating_to_an_unknown_publisher_is_refused(books):
    books.publishers.get.return_value = None

    with pytest.raises(PublisherNotFoundError):
        await books.update_book(3, BookUpdate(publisher_id=99))

    assert_not_saved(books)


@pytest.mark.parametrize(
    "found", [None, Book(id=3)], ids=["isbn_is_free", "isbn_belongs_to_same_book"]
)
async def test_allowed_isbn_change(books, found):
    books.books.get_by_isbn.return_value = found

    book = await books.update_book(3, BookUpdate(isbn=OTHER_ISBN))

    assert book.isbn == OTHER_ISBN
    assert_saved(books)


async def test_unchanged_isbn_is_not_looked_up(books):
    await books.update_book(3, BookUpdate(isbn=ISBN, publisher_id=1))

    books.books.get_by_isbn.assert_not_awaited()
    books.authors.get_many.assert_not_awaited()
    assert_saved(books)


async def test_updating_the_authors(books):
    books.authors.get_many.return_value = [Author(id=2, name="Two")]

    book = await books.update_book(3, BookUpdate(author_ids=[2]))

    assert [author.id for author in book.authors] == [2]
    assert_saved(books)


async def test_book_with_an_active_loan_cannot_be_deleted(books):
    books.copies.has_active_loan.return_value = True

    with pytest.raises(BusinessRuleError) as error:
        await books.delete_book(3)

    assert error.value.code == "book_has_active_loans"
    assert error.value.status_code == 409
    books.books.delete.assert_not_awaited()
    assert_not_saved(books)


async def test_deleting_a_book_with_no_active_loans(books):
    await books.delete_book(3)

    books.copies.has_active_loan.assert_awaited_once_with(7)
    books.books.delete.assert_awaited_once()
    assert_saved(books)


# ---------------------------------------------------------------------- authors


@pytest.fixture
def authors() -> AuthorService:
    service = make(AuthorService, authors=AuthorRepository, countries=CountryRepository)
    service.authors.get_detailed.return_value = Author(id=1, name="Borges")
    service.countries.get.return_value = Country(id=1, name="Argentina")
    return service


async def test_list_authors(authors):
    authors.authors.list_paginated.return_value = ([], 0)

    assert await authors.list_authors(offset=1, limit=2, q="bo") == ([], 0)

    authors.authors.list_paginated.assert_awaited_once_with(offset=1, limit=2, q="bo")


async def test_unknown_author_is_reported_as_not_found(authors):
    authors.authors.get_detailed.return_value = None

    with pytest.raises(AuthorNotFoundError):
        await authors.get_author(99)


async def test_new_author_needs_an_existing_country(authors):
    authors.countries.get.return_value = None

    with pytest.raises(CountryNotFoundError):
        await authors.create_author(AuthorCreate(name="Allende", country_id=99))

    assert_not_saved(authors)


@pytest.mark.parametrize("country_id", [None, 1])
async def test_creating_an_author(authors, country_id):
    return_what_was_added(authors.authors)

    author = await authors.create_author(AuthorCreate(name="Allende", country_id=country_id))

    assert (author.name, author.country_id) == ("Allende", country_id)
    assert_saved(authors)


async def test_author_cannot_move_to_an_unknown_country(authors):
    authors.countries.get.return_value = None

    with pytest.raises(CountryNotFoundError):
        await authors.update_author(1, AuthorUpdate(country_id=99))

    assert_not_saved(authors)


@pytest.mark.parametrize(
    "changes",
    [{"country_id": 1}, {"country_id": None}, {"name": "J. L. Borges"}],
    ids=["known_country", "empty_country", "country_not_sent"],
)
async def test_allowed_author_updates(authors, changes):
    author = await authors.update_author(1, AuthorUpdate(**changes))

    for field, value in changes.items():
        assert getattr(author, field) == value
    assert_saved(authors)


async def test_deleting_an_author(authors):
    await authors.delete_author(1)

    authors.authors.delete.assert_awaited_once()
    assert_saved(authors)


# ------------------------------------------------------------------- publishers


@pytest.fixture
def publishers() -> PublisherService:
    service = make(PublisherService, publishers=PublisherRepository)
    service.publishers.get_by_name.return_value = None
    service.publishers.get.return_value = Publisher(id=1, name="Anagrama")
    return service


async def test_list_publishers(publishers):
    publishers.publishers.list_paginated.return_value = ([], 0)

    assert await publishers.list_publishers(offset=1, limit=2, q="an") == ([], 0)

    publishers.publishers.list_paginated.assert_awaited_once_with(offset=1, limit=2, q="an")


async def test_unknown_publisher_is_reported_as_not_found(publishers):
    publishers.publishers.get.return_value = None

    with pytest.raises(PublisherNotFoundError):
        await publishers.get_publisher(99)


async def test_publisher_names_are_unique(publishers):
    publishers.publishers.get_by_name.return_value = Publisher()

    with pytest.raises(ConflictError):
        await publishers.create_publisher(PublisherCreate(name="Anagrama"))

    assert_not_saved(publishers)


async def test_creating_a_publisher(publishers):
    publisher = await publishers.create_publisher(PublisherCreate(name="Sur"))

    assert publisher.name == "Sur"
    publishers.publishers.add.assert_awaited_once_with(publisher)
    assert_saved(publishers)


async def test_renaming_a_publisher_to_a_used_name_is_refused(publishers):
    publishers.publishers.get_by_name.return_value = Publisher()

    with pytest.raises(ConflictError):
        await publishers.update_publisher(1, PublisherUpdate(name="Sur"))

    assert_not_saved(publishers)


@pytest.mark.parametrize(
    "changes",
    [{"name": "Sur"}, {"name": "Anagrama"}, {"website": "https://example.com"}],
    ids=["free_name", "same_name", "name_not_sent"],
)
async def test_allowed_publisher_updates(publishers, changes):
    publisher = await publishers.update_publisher(1, PublisherUpdate(**changes))

    for field, value in changes.items():
        assert getattr(publisher, field) == value
    assert_saved(publishers)


async def test_deleting_a_publisher(publishers):
    await publishers.delete_publisher(1)

    publishers.publishers.delete.assert_awaited_once()
    assert_saved(publishers)
