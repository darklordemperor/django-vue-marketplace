"""PostgreSQL 18 ORM model for payment_transactions."""

from django.db import models

from apps.payments.domain.value_objects import PaymentStatus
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
