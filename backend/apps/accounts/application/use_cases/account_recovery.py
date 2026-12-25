"""Use cases for changing or resetting a password and confirming an email address."""

from uuid import UUID

from apps.accounts.domain.exceptions import (
    InvalidAccountLinkError,
    UserNotFoundError,
    WrongCurrentPasswordError,
)
from apps.accounts.domain.repositories import (
    AccountLinkTokenPort,
    AccountMailerPort,
    AccountMailQueuePort,
    AccountRecoveryRepository,
    PasswordPolicyPort,
    TokenServicePort,
    UserRepository,
)
from apps.accounts.domain.value_objects import AuthTokens, EmailAddress
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


class RequestPasswordResetUseCase:
    """Queues a reset email without revealing whether the account exists.

    The lookup happens in the worker, so the answer and its timing are the same either way.
    """

    def __init__(self, *, mail_queue: AccountMailQueuePort) -> None:
        self._mail_queue = mail_queue

    def execute(self, email: str) -> None:
        self._mail_queue.queue_password_reset(EmailAddress(email).value)


class ResetPasswordUseCase:
    """Sets a new password from an emailed token, which can be used only once."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        accounts: AccountRecoveryRepository,
        link_tokens: AccountLinkTokenPort,
        password_policy: PasswordPolicyPort,
    ) -> None:
        self._uow = uow
        self._accounts = accounts
        self._link_tokens = link_tokens
        self._password_policy = password_policy

    def execute(self, *, token: str, new_password: str) -> None:
        with self._uow:
            user_id = self._link_tokens.read_password_reset(token)
            user = self._accounts.get_by_id(user_id) if user_id is not None else None
            if user is None or not user.is_active:
                raise InvalidAccountLinkError()
            self._password_policy.ensure_acceptable(
                raw_password=new_password,
                email=user.email,
                full_name=user.full_name,
            )
            self._accounts.set_password(user_id=user.id, raw_password=new_password)
            # Opening the emailed link proves the address belongs to this person
            self._accounts.mark_email_verified(user.id)


class ChangePasswordUseCase:
    """Changes the password of a signed-in user and signs out their other devices.

    Every older token stops working, so the caller gets a new pair to stay signed in.
    """

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        user_repo: UserRepository,
        accounts: AccountRecoveryRepository,
        password_policy: PasswordPolicyPort,
        token_service: TokenServicePort,
    ) -> None:
        self._uow = uow
        self._user_repo = user_repo
        self._accounts = accounts
        self._password_policy = password_policy
        self._token_service = token_service

    def execute(self, *, user_id: UUID, current_password: str, new_password: str) -> AuthTokens:
        with self._uow:
            user = self._accounts.get_by_id(user_id)
            if user is None:
                raise UserNotFoundError()
            if (
                self._user_repo.authenticate(email=user.email, raw_password=current_password)
                is None
            ):
                raise WrongCurrentPasswordError()
            self._password_policy.ensure_acceptable(
                raw_password=new_password,
                email=user.email,
                full_name=user.full_name,
            )
            self._accounts.set_password(user_id=user.id, raw_password=new_password)
            return self._token_service.issue_pair(user)


class VerifyEmailUseCase:
    """Confirms the address an emailed link was sent to. Opening the link twice is harmless."""

    def __init__(
        self,
        *,
        accounts: AccountRecoveryRepository,
        link_tokens: AccountLinkTokenPort,
    ) -> None:
        self._accounts = accounts
        self._link_tokens = link_tokens

    def execute(self, *, token: str) -> None:
        claim = self._link_tokens.read_email_verification(token)
        if claim is None:
            raise InvalidAccountLinkError()
        user_id, email = claim
        user = self._accounts.get_by_id(user_id)
        if user is None or user.email != email:
            raise InvalidAccountLinkError()
        self._accounts.mark_email_verified(user.id)


class ResendEmailVerificationUseCase:
    """Queues another confirmation email unless the address is already confirmed."""

    def __init__(
        self,
        *,
        accounts: AccountRecoveryRepository,
        mail_queue: AccountMailQueuePort,
    ) -> None:
        self._accounts = accounts
        self._mail_queue = mail_queue

    def execute(self, user_id: UUID) -> None:
        user = self._accounts.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if not user.is_email_verified:
            self._mail_queue.queue_email_verification(user.id)


class SendAccountEmailUseCase:
    """Worker side: looks up the account, signs a fresh link, and sends it."""

    def __init__(
        self,
        *,
        accounts: AccountRecoveryRepository,
        link_tokens: AccountLinkTokenPort,
        mailer: AccountMailerPort,
    ) -> None:
        self._accounts = accounts
        self._link_tokens = link_tokens
        self._mailer = mailer

    def password_reset(self, email: str) -> None:
        user = self._accounts.get_by_email(email)
        if user is not None and user.is_active:
            token = self._link_tokens.issue_password_reset(user.id)
            self._mailer.send_password_reset(user, token)

    def email_verification(self, user_id: UUID) -> None:
        user = self._accounts.get_by_id(user_id)
        if user is not None and user.is_active and not user.is_email_verified:
            token = self._link_tokens.issue_email_verification(user)
            self._mailer.send_email_verification(user, token)
