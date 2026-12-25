"""Pure domain entities for Order, SellerSubOrder, and OrderItem snapshots."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.orders.domain.exceptions import (
    InvalidOrderStateTransitionError,
    OrderNotFoundError,
    SubOrderNotFoundError,
)
from apps.orders.domain.value_objects import (
    CLOSED_FULFILLMENT_STATUSES,
    LOST_AFTER,
    RETURN_WINDOW,
    SHIP_WITHIN,
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
    ShippingAddressSnapshot,
)
from shared_kernel.domain.exceptions import ValidationDomainError

_ALLOWED_SELLER_TRANSITIONS: dict[FulfillmentStatus, FulfillmentStatus] = {
    FulfillmentStatus.PROCESSING: FulfillmentStatus.PACKED,
    FulfillmentStatus.PACKED: FulfillmentStatus.SHIPPED,
    FulfillmentStatus.SHIPPED: FulfillmentStatus.DELIVERED,
}


@dataclass(frozen=True, slots=True)
class OrderItem:
    """Immutable snapshot of a purchased SKU variant inside a SellerSubOrder."""

    id: UUID
    sub_order_id: UUID
    sku_id: UUID
    product_name: str
    sku_code: str
    variant_attributes: dict[str, str]
    unit_price_satang: int
    quantity: int
    line_total_satang: int
    flash_sale_item_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class Coupon:
    """Platform-wide or store-scoped promo code with usage limit and expiry."""

    id: UUID
    code: str
    discount_type: CouponDiscountType
    discount_value: int
    store_id: UUID | None
    min_order_satang: int
    max_uses: int
    used_count: int
    expires_at: datetime | None
    is_active: bool
    created_at: datetime

    def ensure_usable(self, *, now: datetime) -> None:
        if not self.is_active:
            raise ValidationDomainError(f"Coupon '{self.code}' is no longer active.")
        if self.expires_at is not None and self.expires_at <= now:
            raise ValidationDomainError(f"Coupon '{self.code}' has expired.")
        if self.used_count >= self.max_uses:
            raise ValidationDomainError(f"Coupon '{self.code}' has reached its redemption limit.")


def allocate_discount_across_sub_orders(
    *,
    sub_subtotals: dict[UUID, int],
    coupon: Coupon,
    now: datetime,
) -> tuple[int, dict[UUID, int]]:
    """Allocate coupon discount in exact satang across SellerSubOrders using largest remainder."""
    coupon.ensure_usable(now=now)
    if coupon.store_id is not None:
        if coupon.store_id not in sub_subtotals:
            raise ValidationDomainError(
                f"Coupon '{coupon.code}' only applies to items from its issuing store."
            )
        eligible = {coupon.store_id: sub_subtotals[coupon.store_id]}
    else:
        eligible = dict(sub_subtotals)

    eligible_total = sum(eligible.values())
    if eligible_total < coupon.min_order_satang:
        min_thb = coupon.min_order_satang / 100
        raise ValidationDomainError(
            f"Coupon '{coupon.code}' requires a minimum eligible subtotal of ฿{min_thb:,.2f}."
        )

    if coupon.discount_type == CouponDiscountType.PERCENTAGE:
        raw_discount = (eligible_total * coupon.discount_value) // 100
    else:
        raw_discount = coupon.discount_value

    # Preserve at least 1 satang payable per eligible sub-order
    max_allowed = max(0, eligible_total - len(eligible))
    total_discount = max(0, min(raw_discount, max_allowed))

    per_store: dict[UUID, int] = {sid: 0 for sid in sub_subtotals}
    if total_discount == 0 or eligible_total == 0:
        return (0, per_store)

    # Largest-remainder allocation guarantees sum(per_store.values()) == total_discount
    remainders: list[tuple[int, str, UUID]] = []
    allocated = 0
    for sid, sub_total in eligible.items():
        numerator = total_discount * sub_total
        share = min(sub_total - 1, numerator // eligible_total)
        per_store[sid] = share
        allocated += share
        remainders.append((numerator % eligible_total, str(sid), sid))

    leftover = total_discount - allocated
    remainders.sort(key=lambda item: (-item[0], item[1]))
    for _, _, sid in remainders:
        if leftover <= 0:
            break
        if per_store[sid] < eligible[sid] - 1:
            per_store[sid] += 1
            leftover -= 1

    return (sum(per_store.values()), per_store)


@dataclass(frozen=True, slots=True)
class SellerSubOrder:
    """Per-vendor order split fulfilled independently by a single seller store."""

    id: UUID
    order_id: UUID
    order_number: str
    buyer_user_id: UUID
    store_id: UUID
    store_name: str
    fulfillment_status: FulfillmentStatus
    subtotal_satang: int
    tracking_number: str
    shipping_address: ShippingAddressSnapshot
    items: tuple[OrderItem, ...]
    created_at: datetime
    updated_at: datetime
    discount_satang: int = 0
    shipping_fee_satang: int = 0
    # Empty until it happens, and on orders from before these dates were kept
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None
    receipt_confirmed_at: datetime | None = None

    @property
    def goods_paid_satang(self) -> int:
        """What the buyer paid for the products, after the discount."""
        return max(1, self.subtotal_satang - self.discount_satang)

    @property
    def paid_satang(self) -> int:
        """What the buyer paid this store in total."""
        return self.goods_paid_satang + self.shipping_fee_satang

    @property
    def ship_by(self) -> datetime:
        return self.created_at + SHIP_WITHIN

    @property
    def return_window_ends_at(self) -> datetime | None:
        """When the buyer can no longer report a problem; None before delivery."""
        if self.receipt_confirmed_at is not None:
            return self.receipt_confirmed_at
        return self.delivered_at + RETURN_WINDOW if self.delivered_at is not None else None

    def can_buyer_cancel(self, *, now: datetime, store_suspended: bool) -> bool:
        if self.fulfillment_status == FulfillmentStatus.PACKED:
            return store_suspended or now >= self.ship_by
        return self.fulfillment_status in {
            FulfillmentStatus.AWAITING_PAYMENT,
            FulfillmentStatus.PROCESSING,
        }

    def can_buyer_confirm_receipt(self) -> bool:
        return self.receipt_confirmed_at is None and self.fulfillment_status in {
            FulfillmentStatus.SHIPPED,
            FulfillmentStatus.DELIVERED,
        }

    def can_buyer_report_problem(self, *, now: datetime) -> bool:
        if self.fulfillment_status == FulfillmentStatus.SHIPPED:
            return now >= (self.shipped_at or self.created_at) + LOST_AFTER
        if self.fulfillment_status == FulfillmentStatus.DELIVERED:
            ends_at = self.return_window_ends_at
            return ends_at is None or now < ends_at
        return False

    def ensure_buyer_can_report_problem(self, *, now: datetime) -> None:
        if self.can_buyer_report_problem(now=now):
            return
        if self.fulfillment_status == FulfillmentStatus.DELIVERED:
            raise InvalidOrderStateTransitionError(
                "The time to report a problem with this shipment has ended."
            )
        raise InvalidOrderStateTransitionError(
            f"You can report a problem after delivery, or when a shipment has been on its "
            f"way for {LOST_AFTER.days} days."
        )

    def confirm_receipt(self, *, now: datetime) -> SellerSubOrder:
        """The buyer has the parcel and is happy with it, whatever the seller recorded."""
        if not self.can_buyer_confirm_receipt():
            raise InvalidOrderStateTransitionError(
                "Only a shipment on its way or delivered can be confirmed as received."
            )
        return replace(
            self,
            fulfillment_status=FulfillmentStatus.DELIVERED,
            delivered_at=self.delivered_at or now,
            receipt_confirmed_at=now,
        )

    def ensure_owned_by(self, store_id: UUID) -> None:
        """Enforce seller tenant isolation (cross-tenant probes surface as 404)."""
        if self.store_id != store_id:
            raise SubOrderNotFoundError()

    def advance_fulfillment(
        self,
        *,
        target_status: FulfillmentStatus,
        now: datetime,
        tracking_number: str = "",
    ) -> SellerSubOrder:
        """Validate and apply seller fulfillment transition."""
        expected_next = _ALLOWED_SELLER_TRANSITIONS.get(self.fulfillment_status)
        if expected_next != target_status:
            raise InvalidOrderStateTransitionError(
                f"Cannot transition sub-order from '{self.fulfillment_status.value}' "
                f"to '{target_status.value}'."
            )

        cleaned_tracking = tracking_number.strip()
        if target_status == FulfillmentStatus.SHIPPED and len(cleaned_tracking) < 3:
            raise InvalidOrderStateTransitionError(
                "A shipping tracking number (at least 3 characters) is required when shipping."
            )

        next_tracking = cleaned_tracking if cleaned_tracking else self.tracking_number
        return replace(
            self,
            fulfillment_status=target_status,
            tracking_number=next_tracking,
            shipped_at=now if target_status == FulfillmentStatus.SHIPPED else self.shipped_at,
            delivered_at=(
                now if target_status == FulfillmentStatus.DELIVERED else self.delivered_at
            ),
        )


@dataclass(frozen=True, slots=True)
class Order:
    """Parent buyer Order aggregate root grouping 1..N per-seller sub-orders."""

    id: UUID
    order_number: str
    buyer_user_id: UUID
    status: OrderStatus
    total_satang: int
    currency: str
    shipping_address: ShippingAddressSnapshot
    idempotency_key: str
    reservation_expires_at: datetime
    sub_orders: tuple[SellerSubOrder, ...]
    created_at: datetime
    updated_at: datetime
    coupon_code: str = ""
    discount_satang: int = 0

    @property
    def shipping_fee_satang(self) -> int:
        """Delivery fees inside the total. Like the total, it drops parts never paid for."""
        return sum(
            sub.shipping_fee_satang
            for sub in self.sub_orders
            if self.status == OrderStatus.CANCELLED
            or sub.fulfillment_status != FulfillmentStatus.CANCELLED
        )

    @property
    def open_sub_orders(self) -> tuple[SellerSubOrder, ...]:
        """Sub-orders that have not already been cancelled or refunded."""
        return tuple(
            sub
            for sub in self.sub_orders
            if sub.fulfillment_status not in CLOSED_FULFILLMENT_STATUSES
        )

    def ensure_buyer_owns(self, buyer_user_id: UUID) -> None:
        """Enforce buyer isolation (other buyers receive 404)."""
        if self.buyer_user_id != buyer_user_id:
            raise OrderNotFoundError()

    def get_sub_order(self, sub_order_id: UUID) -> SellerSubOrder:
        for sub in self.sub_orders:
            if sub.id == sub_order_id:
                return sub
        raise SubOrderNotFoundError()

    def ensure_can_cancel(self) -> None:
        if self.status != OrderStatus.PENDING_PAYMENT:
            raise InvalidOrderStateTransitionError(
                f"Cannot cancel order in status '{self.status.value}'."
            )

    def ensure_can_mark_paid(self) -> None:
        if self.status != OrderStatus.PENDING_PAYMENT:
            raise InvalidOrderStateTransitionError(
                f"Cannot mark order paid from status '{self.status.value}'."
            )

    def ensure_can_refund(self) -> None:
        if self.status != OrderStatus.PAID:
            raise InvalidOrderStateTransitionError(
                f"Only paid orders can be refunded (current: '{self.status.value}')."
            )
        if any(
            sub.fulfillment_status in {FulfillmentStatus.SHIPPED, FulfillmentStatus.DELIVERED}
            for sub in self.sub_orders
        ):
            raise InvalidOrderStateTransitionError(
                "Shipped or delivered items cannot be refunded instantly. "
                "Report a problem with the shipment instead."
            )
