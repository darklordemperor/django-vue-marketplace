"""Django Admin registration for carts."""

from django.contrib import admin

from apps.cart.infrastructure.persistence.models import CartItemModel, CartModel


class CartItemInline(admin.TabularInline):
    model = CartItemModel
    extra = 0
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(CartModel)
class CartAdmin(admin.ModelAdmin):
    list_display = ("user_id", "updated_at")
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [CartItemInline]
