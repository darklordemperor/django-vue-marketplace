"""Use case: Register a new customer account."""

from apps.accounts.application.dto import (
    AuthenticatedSessionResult,
    RegisterCustomerCommand,
    UserProfileResult,
)
from apps.accounts.domain.exceptions import EmailAlreadyRegisteredError
from apps.accounts.domain.repositories import TokenServicePort, UserRepository
from apps.accounts.domain.value_objects import EmailAddress, UserRole
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class RegisterCustomerUseCase:
    """Registers a new buyer account inside a transactional Unit of Work."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        user_repo: UserRepository,
        token_service: TokenServicePort,
    ) -> None:
        self._uow = uow
        self._user_repo = user_repo
        self._token_service = token_service

    def execute(self, cmd: RegisterCustomerCommand) -> AuthenticatedSessionResult:
        """Validate invariants, persist customer, and issue initial token pair."""
        email = EmailAddress(cmd.email)
        cleaned_name = cmd.full_name.strip()
        if len(cleaned_name) < 2:
            raise ValidationDomainError("Full name must be at least 2 characters.")
        if len(cmd.password) < 8:
            raise ValidationDomainError("Password must be at least 8 characters.")

        with self._uow:
            if self._user_repo.exists_by_email(email.value):
                raise EmailAlreadyRegisteredError(email.value)

            user = self._user_repo.create_user(
                email=email.value,
                full_name=cleaned_name,
                raw_password=cmd.password,
                role=UserRole.CUSTOMER,
            )

        tokens = self._token_service.issue_pair(user)
        return AuthenticatedSessionResult(
            user=UserProfileResult.from_entity(user),
            tokens=tokens,
        )
