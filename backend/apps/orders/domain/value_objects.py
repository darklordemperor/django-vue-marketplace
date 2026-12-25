"""Value objects and status enums for multi-vendor orders."""

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum

from shared_kernel.domain.exceptions import ValidationDomainError


class OrderStatus(StrEnum):
    """Parent buyer order payment/lifecycle status."""

    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class FulfillmentStatus(StrEnum):
    """Per-vendor SellerSubOrder shipment lifecycle status."""

    AWAITING_PAYMENT = "awaiting_payment"
    PROCESSING = "processing"
    PACKED = "packed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


# Finished without a sale: payment, cancellation, expiry, and refunds must not touch these again
CLOSED_FULFILLMENT_STATUSES = frozenset({FulfillmentStatus.CANCELLED, FulfillmentStatus.REFUNDED})


# A seller who has not shipped by then loses the right to finish a packed order
SHIP_WITHIN = timedelta(days=5)
# On its way for longer than this, a parcel counts as possibly lost
LOST_AFTER = timedelta(days=14)
# How long after delivery a buyer can report a problem. The seller is paid when it ends.
RETURN_WINDOW = timedelta(days=7)


class CouponDiscountType(StrEnum):
    """Supported promo code calculation modes."""

    PERCENTAGE = "percentage"
    FIXED_SATANG = "fixed_satang"


@dataclass(frozen=True, slots=True)
class ShippingAddressSnapshot:
    """Immutable shipping destination captured at checkout time."""

    recipient_name: str
    phone: str
    address_line: str
    province: str
    postal_code: str

    def __post_init__(self) -> None:
        if len(self.recipient_name.strip()) < 2:
            raise ValidationDomainError("Recipient name must be at least 2 characters.")
        if len(self.phone.strip()) < 8:
            raise ValidationDomainError("A valid contact phone number is required.")
        if len(self.address_line.strip()) < 5:
            raise ValidationDomainError("Shipping address line must be at least 5 characters.")
        if len(self.province.strip()) < 2:
            raise ValidationDomainError("Province is required.")
        if len(self.postal_code.strip()) < 4:
            raise ValidationDomainError("Postal code is required.")
