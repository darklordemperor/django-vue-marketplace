"""Domain exceptions for payment transactions and refunds."""

from shared_kernel.domain.exceptions import (
    ConflictDomainError,
    ExternalServiceDomainError,
    NotFoundDomainError,
    PermissionDeniedDomainError,
    ValidationDomainError,
)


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


class PaymentGatewayError(ExternalServiceDomainError):
    """Raised when the payment provider cannot be reached or refuses a request."""

    code = "payment_gateway_error"

    def __init__(self, reason: str, *, is_retryable: bool) -> None:
        super().__init__("The payment provider could not complete this. Please try again.")
        # For logs and staff only; provider messages are not shown to buyers
        self.reason = reason
        self.is_retryable = is_retryable


class InvalidWebhookError(ValidationDomainError):
    """Raised when a webhook was not signed by the payment provider."""

    code = "invalid_webhook"

    def __init__(self) -> None:
        super().__init__("Webhook signature is not valid.")


class PaymentMethodDisabledError(PermissionDeniedDomainError):
    """Raised when this installation uses a different payment provider."""

    code = "payment_method_disabled"

    def __init__(self) -> None:
        super().__init__("This payment method is not enabled.")
