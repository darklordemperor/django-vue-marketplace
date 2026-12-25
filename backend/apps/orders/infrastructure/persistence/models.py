"""PostgreSQL 18 ORM models for orders, seller_sub_orders, and order_items."""

from django.db import models

from apps.orders.domain.value_objects import (
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
)
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class OrderModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 parent orders table with buyer idempotency constraint."""

    STATUS_CHOICES = [(s.value, s.name.replace("_", " ").title()) for s in OrderStatus]

    order_number = models.CharField(max_length=32, unique=True)
    buyer_user_id = models.UUIDField()
    status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default=OrderStatus.PENDING_PAYMENT.value,
    )
    total_satang = models.BigIntegerField()
    coupon_code = models.CharField(max_length=40, blank=True, default="")
    discount_satang = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=3, default="THB")
    shipping_address = models.JSONField()
    idempotency_key = models.CharField(max_length=120)
    reservation_expires_at = models.DateTimeField()

    class Meta:
        db_table = "orders"
        indexes = [
            models.Index(
                fields=["buyer_user_id", "created_at"],
                name="idx_orders_buyer_created",
            ),
            models.Index(
                fields=["status", "reservation_expires_at"],
                name="idx_orders_status_expires",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["buyer_user_id", "idempotency_key"],
                name="orders_buyer_idempotency_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(total_satang__gt=0),
                name="orders_total_positive_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order_number} ({self.status})"


class SellerSubOrderModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 seller_sub_orders table isolating per-vendor shipments."""

    STATUS_CHOICES = [(s.value, s.name.replace("_", " ").title()) for s in FulfillmentStatus]

    order = models.ForeignKey(
        OrderModel,
        on_delete=models.CASCADE,
        related_name="sub_orders",
    )
    store_id = models.UUIDField()
    store_name = models.CharField(max_length=120)
    fulfillment_status = models.CharField(
        max_length=24,
        choices=STATUS_CHOICES,
        default=FulfillmentStatus.AWAITING_PAYMENT.value,
    )
    subtotal_satang = models.BigIntegerField()
    discount_satang = models.BigIntegerField(default=0)
    shipping_fee_satang = models.BigIntegerField(default=0, db_default=0)
    tracking_number = models.CharField(max_length=120, blank=True, default="")
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    receipt_confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "seller_sub_orders"
        ordering = ("created_at",)
        indexes = [
            models.Index(
                fields=["store_id", "fulfillment_status", "created_at"],
                name="idx_sub_orders_store_status",
            ),
            models.Index(
                fields=["store_id", "created_at"],
                name="idx_sub_orders_store_created",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "store_id"],
                name="seller_sub_orders_order_store_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(subtotal_satang__gt=0),
                name="seller_sub_orders_subtotal_positive_check",
            ),
            models.CheckConstraint(
                condition=models.Q(shipping_fee_satang__gte=0),
                name="seller_sub_orders_shipping_fee_check",
            ),
        ]


class OrderItemModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 immutable order_items snapshot table."""

    sub_order = models.ForeignKey(
        SellerSubOrderModel,
        on_delete=models.CASCADE,
        related_name="items",
    )
    sku_id = models.UUIDField()
    product_name = models.CharField(max_length=200)
    sku_code = models.CharField(max_length=64)
    variant_attributes = models.JSONField(default=dict, blank=True)
    unit_price_satang = models.BigIntegerField()
    quantity = models.PositiveIntegerField()
    line_total_satang = models.BigIntegerField()
    # Which flash-sale quota this line used, so cancelling can give it back
    flash_sale_item_id = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "order_items"
        ordering = ("created_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    quantity__gt=0,
                    unit_price_satang__gt=0,
                    line_total_satang__gt=0,
                ),
                name="order_items_positive_values_check",
            ),
        ]


class CouponModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 coupons table enforcing bounded usage limits and positive discounts."""

    DISCOUNT_TYPE_CHOICES = [
        (CouponDiscountType.PERCENTAGE.value, "Percentage"),
        (CouponDiscountType.FIXED_SATANG.value, "Fixed Satang"),
    ]

    code = models.CharField(max_length=40, unique=True)
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.BigIntegerField()
    store_id = models.UUIDField(null=True, blank=True)
    min_order_satang = models.BigIntegerField(default=0)
    max_uses = models.PositiveIntegerField(default=100)
    used_count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "coupons"
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(
                condition=models.Q(discount_value__gt=0),
                name="coupons_discount_value_positive_check",
            ),
            models.CheckConstraint(
                condition=models.Q(used_count__lte=models.F("max_uses")),
                name="coupons_used_within_limit_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code} ({self.discount_type}:{self.discount_value})"


class DisputeTicketModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 RMA / post-delivery dispute ticket per SellerSubOrder."""

    STATUS_CHOICES = [
        ("open", "Open"),
        ("seller_responded", "Seller Responded"),
        ("approved_refund", "Approved Refund"),
        ("rejected", "Rejected"),
    ]

    sub_order = models.ForeignKey(
        SellerSubOrderModel,
        on_delete=models.CASCADE,
        related_name="disputes",
    )
    order_id = models.UUIDField()
    order_number = models.CharField(max_length=32)
    buyer_user_id = models.UUIDField()
    store_id = models.UUIDField()
    store_name = models.CharField(max_length=120)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default="open")
    reason = models.TextField()
    evidence_url = models.CharField(max_length=500, blank=True, default="")
    seller_response = models.TextField(blank=True, default="")
    admin_notes = models.TextField(blank=True, default="")
    refund_amount_satang = models.BigIntegerField(default=0)
    resolved_by_user_id = models.UUIDField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "dispute_tickets"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["buyer_user_id", "-created_at"], name="idx_dispute_buyer"),
            models.Index(fields=["store_id", "-created_at"], name="idx_dispute_store"),
            models.Index(fields=["status", "-created_at"], name="idx_dispute_status"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["sub_order"],
                condition=models.Q(status__in=["open", "seller_responded"]),
                name="dispute_tickets_one_open_per_sub_order",
            ),
        ]
