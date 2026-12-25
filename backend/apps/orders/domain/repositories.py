"""Domain repository protocol and creation specs for Order aggregates."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from apps.orders.domain.entities import Coupon, Order, SellerSubOrder
from apps.orders.domain.value_objects import (
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
    ShippingAddressSnapshot,
)


@dataclass(frozen=True, slots=True)
class NewOrderItemSpec:
    """Immutable line snapshot specification for persisting an OrderItem."""

    sku_id: UUID
    product_name: str
    sku_code: str
    variant_attributes: dict[str, str]
    unit_price_satang: int
    quantity: int
    line_total_satang: int
    flash_sale_item_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class NewSubOrderSpec:
    """Vendor split specification for persisting a SellerSubOrder."""

    store_id: UUID
    store_name: str
    subtotal_satang: int
    items: tuple[NewOrderItemSpec, ...]
    discount_satang: int = 0
    shipping_fee_satang: int = 0


@dataclass(frozen=True, slots=True)
class SellerSubOrderMetrics:
    """Single-query conditional aggregate metrics for a single seller store."""

    gross_paid_revenue_satang: int
    total_sub_orders: int
    awaiting_fulfillment_count: int
    shipped_count: int
    delivered_count: int
    cancelled_or_refunded_count: int


@dataclass(frozen=True, slots=True)
class PlatformOrderMetrics:
    """Single-query conditional aggregate metrics across all platform orders."""

    paid_gmv_satang: int
    total_orders_count: int
    paid_orders_count: int
    pending_payment_orders_count: int
    overdue_unpaid_orders_count: int
    cancelled_orders_count: int
    refunded_orders_count: int


class OrderRepository(Protocol):
    """Persistence contract for parent Order and SellerSubOrder aggregates."""

    def get_by_idempotency_key(
        self,
        *,
        buyer_user_id: UUID,
        idempotency_key: str,
    ) -> Order | None: ...

    def get_by_id(self, order_id: UUID) -> Order | None: ...

    def get_for_update(self, order_id: UUID) -> Order | None: ...

    def create_split_order(
        self,
        *,
        order_id: UUID,
        order_number: str,
        buyer_user_id: UUID,
        total_satang: int,
        currency: str,
        shipping_address: ShippingAddressSnapshot,
        idempotency_key: str,
        reservation_expires_at: datetime,
        sub_orders: tuple[NewSubOrderSpec, ...],
        coupon_code: str = "",
        discount_satang: int = 0,
    ) -> Order: ...

    def update_order_and_open_sub_statuses(
        self,
        *,
        order_id: UUID,
        order_status: OrderStatus,
        sub_order_status: FulfillmentStatus,
    ) -> Order:
        """Move the order and its sub-orders, skipping any already cancelled or refunded."""
        ...

    def update_single_sub_order_and_parent(
        self,
        *,
        order_id: UUID,
        sub_order_id: UUID,
        sub_order_status: FulfillmentStatus,
        parent_order_status: OrderStatus,
        new_parent_total_satang: int | None = None,
    ) -> Order: ...

    def find_delivered_sub_order_for_skus(
        self,
        *,
        buyer_user_id: UUID,
        sku_ids: set[UUID],
    ) -> UUID | None: ...

    def page_for_buyer(
        self,
        buyer_user_id: UUID,
        *,
        offset: int,
        limit: int,
    ) -> tuple[tuple[Order, ...], int]: ...

    def get_sub_order_for_update(self, sub_order_id: UUID) -> SellerSubOrder | None: ...

    def save_sub_order_fulfillment(self, sub_order: SellerSubOrder) -> SellerSubOrder: ...

    def list_sub_orders_for_store(self, store_id: UUID) -> tuple[SellerSubOrder, ...]: ...

    def page_sub_orders_for_store(
        self,
        store_id: UUID,
        *,
        offset: int,
        limit: int,
    ) -> tuple[tuple[SellerSubOrder, ...], int]: ...

    def list_expired_unpaid_order_ids(
        self,
        *,
        reference_time: datetime,
        limit: int = 100,
    ) -> tuple[UUID, ...]: ...

    def get_seller_sub_order_metrics(self, store_id: UUID) -> SellerSubOrderMetrics: ...

    def get_platform_order_metrics(self, *, reference_time: datetime) -> PlatformOrderMetrics: ...

    def backdate_reservation_expiry(
        self,
        *,
        order_ids: tuple[UUID, ...],
        expires_at: datetime,
    ) -> int: ...


class CouponRepository(Protocol):
    """Persistence contract for promo codes with row-level locking."""

    def get_by_code(self, code: str) -> Coupon | None: ...

    def get_for_update_by_code(self, code: str) -> Coupon | None: ...

    def increment_used_count(self, coupon_id: UUID) -> Coupon: ...

    def decrement_used_count(self, code: str) -> None: ...

    def list_coupons(self) -> tuple[Coupon, ...]: ...

    def create_coupon(
        self,
        *,
        code: str,
        discount_type: CouponDiscountType,
        discount_value: int,
        store_id: UUID | None,
        min_order_satang: int,
        max_uses: int,
        expires_at: datetime | None,
    ) -> Coupon: ...
