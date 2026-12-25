"""Value objects and enums for inventory movements."""

from enum import StrEnum

# A seller is warned when a SKU has this many units left or fewer
LOW_STOCK_THRESHOLD = 3


class StockMovementType(StrEnum):
    """Canonical stock ledger movement types."""

    INITIAL = "initial"
    RESTOCK = "restock"
    ADJUSTMENT = "adjustment"
    RESERVE = "reserve"
    RELEASE = "release"
    DEDUCT = "deduct"


class ReservationStatus(StrEnum):
    """Lifecycle states of a checkout stock reservation."""

    ACTIVE = "active"
    COMMITTED = "committed"
    RELEASED = "released"
