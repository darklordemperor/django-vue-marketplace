"""Django Admin registration for payment transactions."""

from django.contrib import admin

from apps.payments.infrastructure.persistence.models import PaymentTransactionModel


@admin.register(PaymentTransactionModel)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "provider_reference",
        "order_id",
        "amount_satang",
        "status",
        "created_at",
    )
    list_filter = ("status", "provider")
    search_fields = ("provider_reference", "idempotency_key")
    readonly_fields = ("id", "created_at", "updated_at")
