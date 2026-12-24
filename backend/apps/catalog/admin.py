"""Django Admin registration for catalog categories, products, and SKUs."""

from django.contrib import admin

from apps.catalog.infrastructure.persistence.models import (
    CategoryModel,
    ProductModel,
    ProductSkuModel,
)


@admin.register(CategoryModel)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    search_fields = ("name", "slug")
    readonly_fields = ("id", "created_at", "updated_at")


class ProductSkuInline(admin.TabularInline):
    model = ProductSkuModel
    extra = 0
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ProductModel)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status", "min_price_satang", "store_id", "created_at")
    list_filter = ("status", "category")
    search_fields = ("name", "slug")
    readonly_fields = ("id", "created_at", "updated_at")
    inlines = [ProductSkuInline]
