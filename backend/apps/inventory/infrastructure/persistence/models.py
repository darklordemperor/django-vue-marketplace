"""PostgreSQL 18 ORM models for stock_items and stock_movements."""

from django.db import models

from apps.inventory.domain.value_objects import ReservationStatus, StockMovementType
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class StockItemModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 stock_items table enforcing non-negative available & reserved qty."""

    sku_id = models.UUIDField(unique=True)
    store_id = models.UUIDField()
    sku_code = models.CharField(max_length=64)
    product_name = models.CharField(max_length=200)
    available_qty = models.IntegerField(default=0)
    reserved_qty = models.IntegerField(default=0)

    class Meta:
        db_table = "stock_items"
        indexes = [
            models.Index(
                fields=["store_id", "updated_at"],
                name="idx_stock_items_store_updated",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(available_qty__gte=0, reserved_qty__gte=0),
                name="stock_items_non_negative_qty_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.sku_code} (avail={self.available_qty}, res={self.reserved_qty})"


class StockMovementModel(UUIDv7TimestampedModel):
    """Immutable append-only stock_movements audit table."""

    MOVEMENT_CHOICES = [(m.value, m.name.title()) for m in StockMovementType]

    stock_item = models.ForeignKey(
        StockItemModel,
        on_delete=models.CASCADE,
        related_name="movements",
    )
    sku_id = models.UUIDField()
    store_id = models.UUIDField()
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_CHOICES)
    delta_qty = models.IntegerField()
    balance_after = models.IntegerField()
    reason = models.CharField(max_length=255)
    actor_user_id = models.UUIDField()

    class Meta:
        db_table = "stock_movements"
        indexes = [
            models.Index(fields=["sku_id", "created_at"], name="idx_stock_mv_sku_created"),
            models.Index(fields=["store_id", "created_at"], name="idx_stock_mv_store_created"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(delta_qty=0),
                name="stock_movements_nonzero_delta_check",
            ),
        ]


class StockReservationModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 stock_reservations table tracking TTL checkout locks."""

    STATUS_CHOICES = [(s.value, s.name.title()) for s in ReservationStatus]

    order_id = models.UUIDField()
    stock_item = models.ForeignKey(
        StockItemModel,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    sku_id = models.UUIDField()
    store_id = models.UUIDField()
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=ReservationStatus.ACTIVE.value,
    )
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "stock_reservations"
        indexes = [
            models.Index(
                fields=["status", "expires_at"],
                name="idx_stock_res_status_expires",
            ),
            models.Index(
                fields=["order_id", "status"],
                name="idx_stock_res_order_status",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["order_id", "sku_id"],
                name="stock_reservations_order_sku_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0),
                name="stock_reservations_positive_qty_check",
            ),
        ]
