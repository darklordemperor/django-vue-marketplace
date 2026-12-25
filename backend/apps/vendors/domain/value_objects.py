"""Value objects and enums for vendor stores."""

from dataclasses import dataclass
from enum import StrEnum

from shared_kernel.domain.exceptions import ValidationDomainError

MAX_SHIPPING_FEE_SATANG = 1_000_000


@dataclass(frozen=True, slots=True)
class ShippingPolicy:
    """What a store charges per order for delivery."""

    fee_satang: int = 0
    # Orders of at least this much ship for free; None means the fee always applies
    free_from_satang: int | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.fee_satang <= MAX_SHIPPING_FEE_SATANG:
            raise ValidationDomainError("The shipping fee must be between 0 and 10,000 THB.")
        if self.free_from_satang is not None and self.free_from_satang <= 0:
            raise ValidationDomainError("The free shipping amount must be more than 0.")

    def fee_for(self, goods_satang: int) -> int:
        """The fee for goods worth this much before any coupon."""
        if self.free_from_satang is not None and goods_satang >= self.free_from_satang:
            return 0
        return self.fee_satang


class VendorStatus(StrEnum):
    """Lifecycle states of a multi-vendor storefront."""

    PENDING = "pending"
    APPROVED = "approved"
    SUSPENDED = "suspended"


class VendorReviewAction(StrEnum):
    """Admin moderation actions on a vendor store."""

    APPROVE = "approve"
    SUSPEND = "suspend"
