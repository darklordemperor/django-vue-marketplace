"""Domain exceptions for accounts & authentication."""

from shared_kernel.domain.exceptions import (
    AuthenticationDomainError,
    ConflictDomainError,
    NotFoundDomainError,
    PermissionDeniedDomainError,
    ValidationDomainError,
)


class EmailAlreadyRegisteredError(ConflictDomainError):
    """Raised when registering an email that already belongs to an account."""

    code = "email_already_registered"

    def __init__(self, email: str) -> None:
        super().__init__(
            f"An account with email '{email}' already exists.",
            details={"email": email},
        )


class InvalidCredentialsError(AuthenticationDomainError):
    """Raised when email or password authentication fails."""

    code = "invalid_credentials"

    def __init__(self) -> None:
        super().__init__("Invalid email or password.")


class InactiveAccountError(PermissionDeniedDomainError):
    """Raised when a suspended or deactivated user attempts to authenticate."""

    code = "account_inactive"

    def __init__(self) -> None:
        super().__init__("This account has been deactivated.")


class InvalidAccountLinkError(ValidationDomainError):
    """Raised when an emailed link is malformed, expired, or already used."""

    code = "invalid_account_link"

    def __init__(self) -> None:
        super().__init__("This link is invalid or has expired. Please request a new one.")


class WrongCurrentPasswordError(ValidationDomainError):
    """Raised when a signed-in user mistypes the password they want to change.

    Not a 401: that would make the site believe the session itself has ended.
    """

    code = "wrong_current_password"

    def __init__(self) -> None:
        message = "The current password is not correct."
        super().__init__(message, details={"current_password": [message]})


class UserNotFoundError(NotFoundDomainError):
    """Raised when an expected user account does not exist."""

    code = "user_not_found"

    def __init__(self) -> None:
        super().__init__("User account not found.")
