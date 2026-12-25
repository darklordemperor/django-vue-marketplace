"""Pure unit tests for domain entities, value objects, and account use cases (zero DB)."""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from types import TracebackType
from uuid import UUID

import pytest

from apps.accounts.application.dto import LoginCommand, RegisterCustomerCommand
from apps.accounts.application.use_cases.login_user import LoginUserUseCase
from apps.accounts.application.use_cases.register_customer import RegisterCustomerUseCase
from apps.accounts.domain.entities import UserAccount
from apps.accounts.domain.exceptions import (
    EmailAlreadyRegisteredError,
    InactiveAccountError,
    InvalidCredentialsError,
)
from apps.accounts.domain.value_objects import AuthTokens, EmailAddress, UserRole
from shared_kernel.domain.exceptions import ValidationDomainError
from shared_kernel.domain.value_objects import Money


class FakeUnitOfWork:
    """In-memory UnitOfWork double for pure unit testing."""

    def __init__(self) -> None:
        self.entered = False

    def __enter__(self) -> FakeUnitOfWork:
        self.entered = True
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        return None

    def on_commit(self, callback: Callable[[], None]) -> None:
        callback()


class InMemoryUserRepository:
    """In-memory UserRepository fake for unit testing use cases without Django ORM."""

    def __init__(self) -> None:
        self._users: dict[UUID, tuple[UserAccount, str]] = {}

    def exists_by_email(self, email: str) -> bool:
        return any(user.email == email for user, _ in self._users.values())

    def get_by_id(self, user_id: UUID) -> UserAccount | None:
        entry = self._users.get(user_id)
        return entry[0] if entry else None

    def get_display_names(self, user_ids: set[UUID]) -> dict[UUID, str]:
        return {
            uid: self._users[uid][0].full_name
            for uid in user_ids
            if uid in self._users
        }

    def create_user(
        self,
        *,
        email: str,
        full_name: str,
        raw_password: str,
        role: UserRole,
        email_verified: bool = False,
    ) -> UserAccount:
        entity = UserAccount(
            id=uuid.uuid7(),
            email=email,
            full_name=full_name,
            role=role,
            is_active=True,
            created_at=datetime.now(UTC),
            is_email_verified=email_verified,
        )
        self._users[entity.id] = (entity, raw_password)
        return entity

    def authenticate(self, *, email: str, raw_password: str) -> UserAccount | None:
        for user, stored_pw in self._users.values():
            if user.email == email and stored_pw == raw_password:
                return user
        return None

    def update_role(self, *, user_id: UUID, role: UserRole) -> UserAccount:
        user, stored_pw = self._users[user_id]
        updated = UserAccount(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=role,
            is_active=user.is_active,
            created_at=user.created_at,
        )
        self._users[user_id] = (updated, stored_pw)
        return updated

    def seed_inactive(self, email: str, raw_password: str) -> None:
        entity = UserAccount(
            id=uuid.uuid7(),
            email=email,
            full_name="Suspended User",
            role=UserRole.CUSTOMER,
            is_active=False,
            created_at=datetime.now(UTC),
        )
        self._users[entity.id] = (entity, raw_password)


class FakeTokenService:
    """Deterministic TokenServicePort fake."""

    def issue_pair(self, user: UserAccount) -> AuthTokens:
        return AuthTokens(
            access_token=f"access-{user.id}",
            refresh_token=f"refresh-{user.id}",
        )

    def rotate_refresh(self, refresh_token: str) -> AuthTokens:
        return AuthTokens(access_token="rotated-access", refresh_token="rotated-refresh")

    def revoke_refresh(self, refresh_token: str) -> None:
        return None


class FakePasswordPolicy:
    """Accepts every password; the real rules are covered by API tests."""

    def ensure_acceptable(self, *, raw_password: str, email: str, full_name: str) -> None:
        return None


class RecordingMailQueue:
    """Remembers which emails were queued instead of sending them."""

    def __init__(self) -> None:
        self.verifications: list[UUID] = []

    def queue_password_reset(self, email: str) -> None:
        return None

    def queue_email_verification(self, user_id: UUID) -> None:
        self.verifications.append(user_id)


def test_money_value_object_satang_invariants() -> None:
    price = Money(amount_satang=19_900, currency="THB")
    total = price.multiply(3).add(Money(amount_satang=5_000, currency="THB"))
    assert total.amount_satang == 64_700

    with pytest.raises(ValidationDomainError):
        Money(amount_satang=-1)

    with pytest.raises(ValidationDomainError):
        price.add(Money(amount_satang=100, currency="USD"))


def test_email_address_normalizes_and_validates() -> None:
    email = EmailAddress("  Alice.Buyer@Example.COM ")
    assert email.value == "alice.buyer@example.com"

    with pytest.raises(ValidationDomainError):
        EmailAddress("not-an-email")


def test_register_customer_use_case_normalizes_email_and_rejects_duplicate() -> None:
    repo = InMemoryUserRepository()
    uow = FakeUnitOfWork()
    mail_queue = RecordingMailQueue()
    use_case = RegisterCustomerUseCase(
        uow=uow,
        user_repo=repo,
        token_service=FakeTokenService(),
        password_policy=FakePasswordPolicy(),
        mail_queue=mail_queue,
    )

    result = use_case.execute(
        RegisterCustomerCommand(
            email="Buyer@Example.com",
            full_name="  Somchai Jaidee ",
            password="StrongPassword123!",
        )
    )
    assert uow.entered is True
    assert result.user.email == "buyer@example.com"
    assert result.user.full_name == "Somchai Jaidee"
    assert result.user.role == UserRole.CUSTOMER
    assert mail_queue.verifications == [result.user.id]

    with pytest.raises(EmailAlreadyRegisteredError):
        use_case.execute(
            RegisterCustomerCommand(
                email="BUYER@example.com",
                full_name="Duplicate Buyer",
                password="StrongPassword123!",
            )
        )


def test_login_use_case_rejects_bad_password_and_inactive_user() -> None:
    repo = InMemoryUserRepository()
    repo.create_user(
        email="active@example.com",
        full_name="Active Buyer",
        raw_password="Password123!",
        role=UserRole.CUSTOMER,
    )
    repo.seed_inactive("banned@example.com", "Password123!")

    login_uc = LoginUserUseCase(user_repo=repo, token_service=FakeTokenService())

    with pytest.raises(InvalidCredentialsError):
        login_uc.execute(LoginCommand(email="active@example.com", password="wrong"))

    with pytest.raises(InactiveAccountError):
        login_uc.execute(LoginCommand(email="banned@example.com", password="Password123!"))
