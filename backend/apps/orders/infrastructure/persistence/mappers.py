"""ORM <-> Domain Entity mappers for Order, SellerSubOrder, and OrderItem."""

from typing import Any

from apps.orders.domain.entities import Coupon, Order, OrderItem, SellerSubOrder
from apps.orders.domain.value_objects import (
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
    ShippingAddressSnapshot,
)
from apps.orders.infrastructure.persistence.models import (
    CouponModel,
    OrderItemModel,
    OrderModel,
    SellerSubOrderModel,
)


class OrderMapper:
    """Translates prefetched OrderModel hierarchies into immutable domain entities."""

    @staticmethod
    def address_from_json(raw: Any) -> ShippingAddressSnapshot:
        data = raw if isinstance(raw, dict) else {}
        return ShippingAddressSnapshot(
            recipient_name=str(data.get("recipient_name", "Recipient")),
            phone=str(data.get("phone", "00000000")),
            address_line=str(data.get("address_line", "Address")),
            province=str(data.get("province", "Bangkok")),
            postal_code=str(data.get("postal_code", "10110")),
        )

    @staticmethod
    def address_to_json(addr: ShippingAddressSnapshot) -> dict[str, str]:
        return {
            "recipient_name": addr.recipient_name,
            "phone": addr.phone,
            "address_line": addr.address_line,
            "province": addr.province,
            "postal_code": addr.postal_code,
        }

    @staticmethod
    def item_to_domain(record: OrderItemModel) -> OrderItem:
        raw_attrs = record.variant_attributes if isinstance(record.variant_attributes, dict) else {}
        return OrderItem(
            id=record.id,
            sub_order_id=record.sub_order_id,
            sku_id=record.sku_id,
            product_name=record.product_name,
            sku_code=record.sku_code,
            variant_attributes={str(k): str(v) for k, v in raw_attrs.items()},
            unit_price_satang=int(record.unit_price_satang),
            quantity=record.quantity,
            line_total_satang=int(record.line_total_satang),
            flash_sale_item_id=record.flash_sale_item_id,
        )

    @staticmethod
    def sub_order_to_domain(record: SellerSubOrderModel) -> SellerSubOrder:
        parent = record.order
        items = tuple(OrderMapper.item_to_domain(i) for i in record.items.all())
        return SellerSubOrder(
            id=record.id,
            order_id=record.order_id,
            order_number=parent.order_number,
            buyer_user_id=parent.buyer_user_id,
            store_id=record.store_id,
            store_name=record.store_name,
            fulfillment_status=FulfillmentStatus(record.fulfillment_status),
            subtotal_satang=int(record.subtotal_satang),
            discount_satang=int(record.discount_satang),
            shipping_fee_satang=int(record.shipping_fee_satang),
            shipped_at=record.shipped_at,
            delivered_at=record.delivered_at,
            receipt_confirmed_at=record.receipt_confirmed_at,
            tracking_number=record.tracking_number,
            shipping_address=OrderMapper.address_from_json(parent.shipping_address),
            items=items,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    @staticmethod
    def order_to_domain(record: OrderModel) -> Order:
        subs = tuple(OrderMapper.sub_order_to_domain(sub) for sub in record.sub_orders.all())
        return Order(
            id=record.id,
            order_number=record.order_number,
            buyer_user_id=record.buyer_user_id,
            status=OrderStatus(record.status),
            total_satang=int(record.total_satang),
            coupon_code=record.coupon_code,
            discount_satang=int(record.discount_satang),
            currency=record.currency,
            shipping_address=OrderMapper.address_from_json(record.shipping_address),
            idempotency_key=record.idempotency_key,
            reservation_expires_at=record.reservation_expires_at,
            sub_orders=subs,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    @staticmethod
    def coupon_to_domain(record: CouponModel) -> Coupon:
        return Coupon(
            id=record.id,
            code=record.code,
            discount_type=CouponDiscountType(record.discount_type),
            discount_value=int(record.discount_value),
            store_id=record.store_id,
            min_order_satang=int(record.min_order_satang),
            max_uses=int(record.max_uses),
            used_count=int(record.used_count),
            expires_at=record.expires_at,
            is_active=record.is_active,
            created_at=record.created_at,
        )
