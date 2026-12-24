"""Django Admin registration for vendor stores."""

from django.contrib import admin

from apps.vendors.infrastructure.persistence.models import VendorStoreModel


@admin.register(VendorStoreModel)
class VendorStoreAdmin(admin.ModelAdmin):
    list_display = ("store_name", "slug", "status", "owner_user_id", "created_at")
    list_filter = ("status",)
    search_fields = ("store_name", "slug")
    readonly_fields = ("id", "created_at", "updated_at")
