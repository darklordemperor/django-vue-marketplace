"""PostgreSQL 18 ORM models for carts and cart_items."""

from django.db import models

from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class CartModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 carts table (1 cart per user)."""

    user_id = models.UUIDField(unique=True)

    class Meta:
        db_table = "carts"


class CartItemModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 cart_items table enforcing unique (cart, sku_id) and positive qty."""

    cart = models.ForeignKey(
        CartModel,
        on_delete=models.CASCADE,
        related_name="items",
    )
    sku_id = models.UUIDField()
    quantity = models.PositiveIntegerField()

    class Meta:
        db_table = "cart_items"
        ordering = ("created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "sku_id"],
                name="cart_items_cart_sku_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0, quantity__lte=99),
                name="cart_items_qty_bounds_check",
            ),
        ]
