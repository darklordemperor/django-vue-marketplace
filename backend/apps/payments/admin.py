"""Django Admin registration for payment transactions."""

from django.contrib import admin

from apps.payments.infrastructure.persistence.models import (
    GatewayRefundModel,
    PaymentTransactionModel,
)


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


@admin.register(GatewayRefundModel)
class GatewayRefundAdmin(admin.ModelAdmin):
    """Shows refunds that failed and must be sent by hand in the provider's dashboard."""

    list_display = ("payment_reference", "amount_satang", "status", "attempts", "last_error")
    list_filter = ("status",)
    search_fields = ("payment_reference", "provider_refund_id")
    readonly_fields = ("id", "created_at", "updated_at")
