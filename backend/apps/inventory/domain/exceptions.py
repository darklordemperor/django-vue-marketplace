"""Domain exceptions for inventory & stock invariants."""

from uuid import UUID

from shared_kernel.domain.exceptions import ConflictDomainError, NotFoundDomainError


class StockItemNotFoundError(NotFoundDomainError):
    """Raised when a SKU stock item does not exist or belongs to another vendor."""

    code = "stock_item_not_found"

    def __init__(self) -> None:
        super().__init__("Stock item not found.")


class InsufficientStockError(ConflictDomainError):
    """Raised when a stock deduction or negative adjustment exceeds available_qty."""

    code = "insufficient_stock"

    def __init__(self, *, sku_id: UUID, requested: int, available: int) -> None:
        super().__init__(
            f"Insufficient available stock (available: {available}, requested: {requested}).",
            details={
                "sku_id": str(sku_id),
                "requested": requested,
                "available": available,
            },
        )
