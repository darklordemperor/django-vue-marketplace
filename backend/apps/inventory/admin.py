"""Django Admin registration for inventory stock & movements."""

from django.contrib import admin

from apps.inventory.infrastructure.persistence.models import StockItemModel, StockMovementModel


@admin.register(StockItemModel)
class StockItemAdmin(admin.ModelAdmin):
    list_display = (
        "sku_code",
        "product_name",
        "available_qty",
        "reserved_qty",
        "store_id",
        "updated_at",
    )
    search_fields = ("sku_code", "product_name")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(StockMovementModel)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "sku_id",
        "movement_type",
        "delta_qty",
        "balance_after",
        "reason",
        "created_at",
    )
    list_filter = ("movement_type",)
    readonly_fields = ("id", "created_at", "updated_at")
