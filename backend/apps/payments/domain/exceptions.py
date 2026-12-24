"""Domain exceptions for payment transactions and refunds."""

from shared_kernel.domain.exceptions import ConflictDomainError, NotFoundDomainError


class PaymentNotFoundError(NotFoundDomainError):
    """Raised when a succeeded payment transaction cannot be found for an order."""

    code = "payment_not_found"

    def __init__(self) -> None:
        super().__init__("No succeeded payment found for this order.")


class OrderNotPayableError(ConflictDomainError):
    """Raised when attempting to pay an order that is already paid, cancelled, or refunded."""

    code = "order_not_payable"


class DuplicatePaymentIdempotencyMismatchError(ConflictDomainError):
    """Raised when an idempotency key is reused against a different order."""

    code = "idempotency_key_mismatch"

    def __init__(self) -> None:
        super().__init__("Idempotency key was already used for a different payment request.")
