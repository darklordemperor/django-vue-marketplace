"""Application commands and output DTOs for orders and seller sub-orders."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.orders.domain.entities import Coupon, Order, OrderItem, SellerSubOrder
from apps.orders.domain.value_objects import (
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
    ShippingAddressSnapshot,
)


@dataclass(frozen=True, slots=True)
class PlaceOrderCommand:
    """Buyer checkout command reading cart items and splitting per vendor."""

    buyer_user_id: UUID
    recipient_name: str
    phone: str
    address_line: str
    province: str
    postal_code: str
    idempotency_key: str
    coupon_code: str = ""
    # What the buyer saw on the checkout page. The order is refused when it became different.
    expected_total_satang: int | None = None


@dataclass(frozen=True, slots=True)
class CreateCouponCommand:
    """Admin command to create a platform or store-specific promo code."""

    code: str
    discount_type: CouponDiscountType
    discount_value: int
    store_id: UUID | None = None
    min_order_satang: int = 0
    max_uses: int = 100
    expires_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class CouponResult:
    """Read-only promo code representation."""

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

    @classmethod
    def from_entity(cls, entity: Coupon) -> CouponResult:
        return cls(
            id=entity.id,
            code=entity.code,
            discount_type=entity.discount_type,
            discount_value=entity.discount_value,
            store_id=entity.store_id,
            min_order_satang=entity.min_order_satang,
            max_uses=entity.max_uses,
            used_count=entity.used_count,
            expires_at=entity.expires_at,
            is_active=entity.is_active,
            created_at=entity.created_at,
        )


@dataclass(frozen=True, slots=True)
class CouponPreviewResult:
    """Preview calculation for applying a coupon to the buyer's current cart."""

    coupon_code: str
    subtotal_satang: int
    discount_satang: int
    final_total_satang: int


@dataclass(frozen=True, slots=True)
class AdvanceFulfillmentCommand:
    """Seller command advancing fulfillment state of an owned SellerSubOrder."""

    actor_user_id: UUID
    sub_order_id: UUID
    target_status: FulfillmentStatus
    tracking_number: str = ""


@dataclass(frozen=True, slots=True)
class OrderItemResult:
    """Read-only order line snapshot."""

    id: UUID
    sku_id: UUID
    product_name: str
    sku_code: str
    variant_attributes: dict[str, str]
    unit_price_satang: int
    quantity: int
    line_total_satang: int

    @classmethod
    def from_entity(cls, entity: OrderItem) -> OrderItemResult:
        return cls(
            id=entity.id,
            sku_id=entity.sku_id,
            product_name=entity.product_name,
            sku_code=entity.sku_code,
            variant_attributes=dict(entity.variant_attributes),
            unit_price_satang=entity.unit_price_satang,
            quantity=entity.quantity,
            line_total_satang=entity.line_total_satang,
        )


@dataclass(frozen=True, slots=True)
class SellerSubOrderResult:
    """Read-only SellerSubOrder representation."""

    id: UUID
    order_id: UUID
    order_number: str
    buyer_user_id: UUID
    store_id: UUID
    store_name: str
    fulfillment_status: FulfillmentStatus
    subtotal_satang: int
    discount_satang: int
    tracking_number: str
    shipping_address: ShippingAddressSnapshot
    items: tuple[OrderItemResult, ...]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: SellerSubOrder) -> SellerSubOrderResult:
        return cls(
            id=entity.id,
            order_id=entity.order_id,
            order_number=entity.order_number,
            buyer_user_id=entity.buyer_user_id,
            store_id=entity.store_id,
            store_name=entity.store_name,
            fulfillment_status=entity.fulfillment_status,
            subtotal_satang=entity.subtotal_satang,
            discount_satang=entity.discount_satang,
            tracking_number=entity.tracking_number,
            shipping_address=entity.shipping_address,
            items=tuple(OrderItemResult.from_entity(i) for i in entity.items),
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class OrderDetailResult:
    """Complete buyer Order representation with per-vendor sub-order splits."""

    id: UUID
    order_number: str
    buyer_user_id: UUID
    status: OrderStatus
    total_satang: int
    coupon_code: str
    discount_satang: int
    currency: str
    shipping_address: ShippingAddressSnapshot
    idempotency_key: str
    reservation_expires_at: datetime
    sub_orders: tuple[SellerSubOrderResult, ...]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: Order) -> OrderDetailResult:
        return cls(
            id=entity.id,
            order_number=entity.order_number,
            buyer_user_id=entity.buyer_user_id,
            status=entity.status,
            total_satang=entity.total_satang,
            coupon_code=entity.coupon_code,
            discount_satang=entity.discount_satang,
            currency=entity.currency,
            shipping_address=entity.shipping_address,
            idempotency_key=entity.idempotency_key,
            reservation_expires_at=entity.reservation_expires_at,
            sub_orders=tuple(SellerSubOrderResult.from_entity(s) for s in entity.sub_orders),
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class ExpiredOrdersSweepResult:
    """Summary returned by the unpaid reservation expiry worker / command."""

    expired_count: int
    expired_order_numbers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SellerAnalyticsResult:
    """Aggregated analytics KPIs for an authenticated seller's store."""

    gross_paid_revenue_satang: int
    total_sub_orders: int
    awaiting_fulfillment_count: int
    shipped_count: int
    delivered_count: int
    cancelled_or_refunded_count: int
    total_skus: int
    total_available_units: int
    total_reserved_units: int
    low_stock_skus_count: int
    out_of_stock_skus_count: int


@dataclass(frozen=True, slots=True)
class PlatformAdminAnalyticsResult:
    """Aggregated platform-wide KPIs for Admin Control Center."""

    paid_gmv_satang: int
    total_orders_count: int
    paid_orders_count: int
    pending_payment_orders_count: int
    overdue_unpaid_orders_count: int
    cancelled_orders_count: int
    refunded_orders_count: int
    total_stores: int
    pending_stores_count: int
    approved_stores_count: int
    suspended_stores_count: int
    active_products_count: int
    active_categories_count: int
