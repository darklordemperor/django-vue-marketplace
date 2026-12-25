"""Domain exceptions for orders and fulfillment state machines."""

from uuid import UUID

from shared_kernel.domain.exceptions import (
    ConflictDomainError,
    NotFoundDomainError,
    ValidationDomainError,
)


class EmptyCheckoutError(ValidationDomainError):
    """Raised when attempting checkout with an empty cart."""

    code = "empty_checkout"

    def __init__(self) -> None:
        super().__init__("Cannot place an order with an empty cart.")


class OrderNotFoundError(NotFoundDomainError):
    """Raised when an order does not exist or belongs to another buyer."""

    code = "order_not_found"

    def __init__(self) -> None:
        super().__init__("Order not found.")


class SubOrderNotFoundError(NotFoundDomainError):
    """Raised when a seller sub-order does not exist or belongs to another vendor."""

    code = "sub_order_not_found"

    def __init__(self) -> None:
        super().__init__("Seller sub-order not found.")


class OrderSkuUnavailableError(ConflictDomainError):
    """Raised when a cart SKU becomes inactive or suspended before checkout completes."""

    code = "order_sku_unavailable"

    def __init__(self, sku_id: UUID) -> None:
        super().__init__(
            "One or more items in your cart are no longer available.",
            details={"sku_id": str(sku_id)},
        )


class OrderTotalChangedError(ConflictDomainError):
    """Raised when the total is no longer what the buyer saw on the checkout page."""

    code = "order_total_changed"

    def __init__(self, total_satang: int) -> None:
        super().__init__(
            "A price in your cart just changed. Check the new total, then order again.",
            details={"total_satang": total_satang},
        )


class InvalidOrderStateTransitionError(ConflictDomainError):
    """Raised when an order or sub-order transition violates state machine rules."""

    code = "invalid_order_transition"
