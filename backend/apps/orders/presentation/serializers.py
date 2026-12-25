"""Request and response serializers for buyer orders and seller sub-orders."""

from rest_framework import serializers

from apps.orders.domain.value_objects import (
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
)


class PlaceOrderRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/orders/checkout/."""

    recipient_name = serializers.CharField(min_length=2, max_length=120)
    phone = serializers.CharField(min_length=8, max_length=32)
    address_line = serializers.CharField(min_length=5, max_length=300)
    province = serializers.CharField(min_length=2, max_length=100)
    postal_code = serializers.CharField(min_length=4, max_length=20)
    idempotency_key = serializers.CharField(min_length=6, max_length=120)
    coupon_code = serializers.CharField(required=False, allow_blank=True, max_length=40, default="")
    expected_total_satang = serializers.IntegerField(
        required=False,
        min_value=0,
        help_text="The total shown to the buyer. 409 when a price or discount changed since.",
    )


class CouponPreviewRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/orders/coupons/preview/."""

    coupon_code = serializers.CharField(min_length=3, max_length=40)


class CouponPreviewResponseSerializer(serializers.Serializer):
    """Discount preview response for the buyer's current cart."""

    coupon_code = serializers.CharField(read_only=True)
    subtotal_satang = serializers.IntegerField(read_only=True)
    discount_satang = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    final_total_satang = serializers.IntegerField(read_only=True)


class CreateCouponRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/orders/admin/coupons/."""

    code = serializers.CharField(min_length=3, max_length=40)
    discount_type = serializers.ChoiceField(choices=[d.value for d in CouponDiscountType])
    discount_value = serializers.IntegerField(min_value=1)
    store_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    min_order_satang = serializers.IntegerField(required=False, min_value=0, default=0)
    max_uses = serializers.IntegerField(required=False, min_value=1, default=100)
    expires_at = serializers.DateTimeField(required=False, allow_null=True, default=None)


class CouponResponseSerializer(serializers.Serializer):
    """Wire representation of a Coupon."""

    id = serializers.UUIDField(read_only=True)
    code = serializers.CharField(read_only=True)
    discount_type = serializers.ChoiceField(
        choices=[d.value for d in CouponDiscountType],
        read_only=True,
    )
    discount_value = serializers.IntegerField(read_only=True)
    store_id = serializers.UUIDField(read_only=True, allow_null=True)
    min_order_satang = serializers.IntegerField(read_only=True)
    max_uses = serializers.IntegerField(read_only=True)
    used_count = serializers.IntegerField(read_only=True)
    expires_at = serializers.DateTimeField(read_only=True, allow_null=True)
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class AdvanceFulfillmentRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/orders/seller/sub-orders/<id>/fulfillment/."""

    target_status = serializers.ChoiceField(
        choices=[
            FulfillmentStatus.PACKED.value,
            FulfillmentStatus.SHIPPED.value,
            FulfillmentStatus.DELIVERED.value,
        ]
    )
    tracking_number = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=120,
        default="",
    )


class ShippingAddressResponseSerializer(serializers.Serializer):
    """Wire representation of ShippingAddressSnapshot."""

    recipient_name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)
    address_line = serializers.CharField(read_only=True)
    province = serializers.CharField(read_only=True)
    postal_code = serializers.CharField(read_only=True)


class OrderItemResponseSerializer(serializers.Serializer):
    """Wire representation of an immutable OrderItem snapshot."""

    id = serializers.UUIDField(read_only=True)
    sku_id = serializers.UUIDField(read_only=True)
    product_name = serializers.CharField(read_only=True)
    sku_code = serializers.CharField(read_only=True)
    variant_attributes = serializers.DictField(child=serializers.CharField(), read_only=True)
    unit_price_satang = serializers.IntegerField(read_only=True)
    quantity = serializers.IntegerField(read_only=True)
    line_total_satang = serializers.IntegerField(read_only=True)


class SellerSubOrderResponseSerializer(serializers.Serializer):
    """Wire representation of a per-vendor SellerSubOrder."""

    id = serializers.UUIDField(read_only=True)
    order_id = serializers.UUIDField(read_only=True)
    order_number = serializers.CharField(read_only=True)
    buyer_user_id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    fulfillment_status = serializers.ChoiceField(
        choices=[s.value for s in FulfillmentStatus],
        read_only=True,
    )
    subtotal_satang = serializers.IntegerField(read_only=True)
    discount_satang = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    paid_satang = serializers.IntegerField(
        read_only=True, help_text="Products after the discount, plus the shipping fee."
    )
    tracking_number = serializers.CharField(read_only=True)
    shipping_address = ShippingAddressResponseSerializer(read_only=True)
    items = OrderItemResponseSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    ship_by = serializers.DateTimeField(read_only=True)
    shipped_at = serializers.DateTimeField(read_only=True, allow_null=True)
    delivered_at = serializers.DateTimeField(read_only=True, allow_null=True)
    receipt_confirmed_at = serializers.DateTimeField(read_only=True, allow_null=True)
    return_window_ends_at = serializers.DateTimeField(read_only=True, allow_null=True)
    can_buyer_cancel = serializers.BooleanField(read_only=True)
    can_buyer_confirm_receipt = serializers.BooleanField(read_only=True)
    can_buyer_report_problem = serializers.BooleanField(read_only=True)


class OrderDetailResponseSerializer(serializers.Serializer):
    """Wire representation of a buyer Order and its per-vendor SellerSubOrders."""

    id = serializers.UUIDField(read_only=True)
    order_number = serializers.CharField(read_only=True)
    buyer_user_id = serializers.UUIDField(read_only=True)
    status = serializers.ChoiceField(choices=[s.value for s in OrderStatus], read_only=True)
    total_satang = serializers.IntegerField(read_only=True)
    coupon_code = serializers.CharField(read_only=True)
    discount_satang = serializers.IntegerField(read_only=True)
    shipping_fee_satang = serializers.IntegerField(read_only=True)
    currency = serializers.CharField(read_only=True)
    shipping_address = ShippingAddressResponseSerializer(read_only=True)
    idempotency_key = serializers.CharField(read_only=True)
    reservation_expires_at = serializers.DateTimeField(read_only=True)
    sub_orders = SellerSubOrderResponseSerializer(many=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class PagedOrderDetailResponseSerializer(serializers.Serializer):
    """Paginated buyer order envelope."""

    items = OrderDetailResponseSerializer(many=True, read_only=True)
    total_count = serializers.IntegerField(read_only=True)
    page = serializers.IntegerField(read_only=True)
    page_size = serializers.IntegerField(read_only=True)
    total_pages = serializers.IntegerField(read_only=True)


class PagedSellerSubOrderResponseSerializer(serializers.Serializer):
    """Paginated seller sub-order envelope."""

    items = SellerSubOrderResponseSerializer(many=True, read_only=True)
    total_count = serializers.IntegerField(read_only=True)
    page = serializers.IntegerField(read_only=True)
    page_size = serializers.IntegerField(read_only=True)
    total_pages = serializers.IntegerField(read_only=True)


class ExpiredOrdersSweepResponseSerializer(serializers.Serializer):
    """Wire representation of an overdue reservation expiry sweep."""

    expired_count = serializers.IntegerField(read_only=True)
    expired_order_numbers = serializers.ListField(
        child=serializers.CharField(),
        read_only=True,
    )


class SellerAnalyticsResponseSerializer(serializers.Serializer):
    """Wire representation of Seller Studio analytics KPIs."""

    gross_paid_revenue_satang = serializers.IntegerField(read_only=True)
    total_sub_orders = serializers.IntegerField(read_only=True)
    awaiting_fulfillment_count = serializers.IntegerField(read_only=True)
    shipped_count = serializers.IntegerField(read_only=True)
    delivered_count = serializers.IntegerField(read_only=True)
    cancelled_or_refunded_count = serializers.IntegerField(read_only=True)
    total_skus = serializers.IntegerField(read_only=True)
    total_available_units = serializers.IntegerField(read_only=True)
    total_reserved_units = serializers.IntegerField(read_only=True)
    low_stock_skus_count = serializers.IntegerField(read_only=True)
    out_of_stock_skus_count = serializers.IntegerField(read_only=True)


class PlatformAdminAnalyticsResponseSerializer(serializers.Serializer):
    """Wire representation of Platform Admin Control Center analytics KPIs."""

    paid_gmv_satang = serializers.IntegerField(read_only=True)
    total_orders_count = serializers.IntegerField(read_only=True)
    paid_orders_count = serializers.IntegerField(read_only=True)
    pending_payment_orders_count = serializers.IntegerField(read_only=True)
    overdue_unpaid_orders_count = serializers.IntegerField(read_only=True)
    cancelled_orders_count = serializers.IntegerField(read_only=True)
    refunded_orders_count = serializers.IntegerField(read_only=True)
    total_stores = serializers.IntegerField(read_only=True)
    pending_stores_count = serializers.IntegerField(read_only=True)
    approved_stores_count = serializers.IntegerField(read_only=True)
    suspended_stores_count = serializers.IntegerField(read_only=True)
    active_products_count = serializers.IntegerField(read_only=True)
    active_categories_count = serializers.IntegerField(read_only=True)


class DisputeTicketResponseSerializer(serializers.Serializer):  # type: ignore[type-arg]
    """Wire representation of a post-delivery RMA / Dispute ticket."""

    id = serializers.UUIDField(read_only=True)
    sub_order_id = serializers.UUIDField(read_only=True)
    order_id = serializers.UUIDField(read_only=True)
    order_number = serializers.CharField(read_only=True)
    buyer_user_id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    reason = serializers.CharField(read_only=True)
    evidence_url = serializers.CharField(read_only=True)
    seller_response = serializers.CharField(read_only=True)
    admin_notes = serializers.CharField(read_only=True)
    refund_amount_satang = serializers.IntegerField(read_only=True)
    resolved_at = serializers.DateTimeField(allow_null=True, read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class OpenDisputeRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    reason = serializers.CharField(min_length=5, max_length=2000)
    evidence_url = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=500
    )


class SellerRespondDisputeRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    seller_response = serializers.CharField(min_length=5, max_length=2000)


class AdminResolveDisputeRequestSerializer(serializers.Serializer):  # type: ignore[type-arg]
    decision = serializers.ChoiceField(choices=["approve_refund", "reject"])
    admin_notes = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=2000
    )
