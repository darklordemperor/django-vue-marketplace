"""Domain exceptions for shopping cart invariants."""

from uuid import UUID

from shared_kernel.domain.exceptions import ConflictDomainError

MAX_CART_LINE_QTY = 99


class CartSkuUnavailableError(ConflictDomainError):
    """Raised when a requested SKU is inactive, suspended, or lacks available stock."""

    code = "cart_sku_unavailable"

    def __init__(self, *, sku_id: UUID, message: str, available_qty: int = 0) -> None:
        super().__init__(
            message,
            details={"sku_id": str(sku_id), "available_qty": available_qty},
        )
