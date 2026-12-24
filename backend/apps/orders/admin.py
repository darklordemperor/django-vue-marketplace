"""Django Admin registration for orders and seller sub-orders."""

from django.contrib import admin

from apps.orders.infrastructure.persistence.models import (
    OrderItemModel,
    OrderModel,
    SellerSubOrderModel,
)


class SellerSubOrderInline(admin.TabularInline):
    model = SellerSubOrderModel
    extra = 0
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(OrderModel)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "status", "total_satang", "buyer_user_id", "created_at")
    list_filter = ("status",)
    search_fields = ("order_number",)
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [SellerSubOrderInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItemModel
    extra = 0
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(SellerSubOrderModel)
class SellerSubOrderAdmin(admin.ModelAdmin):
    list_display = (
        "store_name",
        "fulfillment_status",
        "subtotal_satang",
        "tracking_number",
        "created_at",
    )
    list_filter = ("fulfillment_status",)
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [OrderItemInline]
