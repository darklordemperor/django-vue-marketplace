"""PostgreSQL 18 ORM model for payment_transactions."""

from django.db import models

from apps.payments.domain.value_objects import GatewayRefundStatus, PaymentStatus
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class PaymentTransactionModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 payment_transactions table enforcing unique idempotency_key."""

    STATUS_CHOICES = [(s.value, s.name.title()) for s in PaymentStatus]

    order_id = models.UUIDField()
    buyer_user_id = models.UUIDField()
    amount_satang = models.BigIntegerField()
    currency = models.CharField(max_length=3, default="THB")
    provider = models.CharField(max_length=32, default="mock_gateway")
    provider_reference = models.CharField(max_length=64, unique=True)
    idempotency_key = models.CharField(max_length=120, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    failure_reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "payment_transactions"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["order_id", "status"],
                name="idx_payments_order_status",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_satang__gt=0),
                name="payment_transactions_amount_positive_check",
            ),
        ]


class GatewayRefundModel(UUIDv7TimestampedModel):
    """Refunds to send through the payment provider, saved with the order change they belong to."""

    payment_reference = models.CharField(max_length=64)
    amount_satang = models.BigIntegerField()
    idempotency_key = models.CharField(max_length=120, unique=True)
    status = models.CharField(
        max_length=20,
        choices=[(s.value, s.name.title()) for s in GatewayRefundStatus],
        default=GatewayRefundStatus.PENDING.value,
    )
    attempts = models.PositiveIntegerField(default=0)
    provider_refund_id = models.CharField(max_length=64, blank=True, default="")
    last_error = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "gateway_refunds"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["status", "created_at"], name="idx_gw_refunds_status_created"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_satang__gt=0),
                name="gateway_refunds_amount_positive_check",
            ),
        ]
