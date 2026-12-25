"""PostgreSQL 18 ORM models for immutable payout ledger entries and withdrawal requests."""

from django.db import models

from apps.payouts.domain.entities import LedgerEntryType, PayoutRequestStatus
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class PayoutLedgerEntryModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 payout_ledger_entries immutable double-entry table."""

    TYPE_CHOICES = [(t.value, t.name.replace("_", " ").title()) for t in LedgerEntryType]

    store_id = models.UUIDField()
    sub_order_id = models.UUIDField(null=True, blank=True)
    entry_type = models.CharField(max_length=24, choices=TYPE_CHOICES)
    signed_amount_satang = models.BigIntegerField()
    description = models.CharField(max_length=255)
    idempotency_key = models.CharField(max_length=120, unique=True)

    class Meta:
        db_table = "payout_ledger_entries"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["store_id", "created_at"],
                name="idx_payout_ledger_store_dt",
            ),
        ]


class EarningsHoldModel(UUIDv7TimestampedModel):
    """Which sales a seller cannot withdraw yet. Kept apart so ledger rows never change."""

    store_id = models.UUIDField()
    sub_order_id = models.UUIDField(unique=True)
    release_at = models.DateTimeField()
    # An open dispute holds the money past release_at
    is_disputed = models.BooleanField(default=False)

    class Meta:
        db_table = "payout_earnings_holds"
        indexes = [
            models.Index(fields=["store_id", "release_at"], name="idx_payout_holds_store"),
        ]


class PayoutRequestModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 payout_requests table for seller withdrawal settlements."""

    STATUS_CHOICES = [(s.value, s.name.title()) for s in PayoutRequestStatus]

    store_id = models.UUIDField()
    store_name = models.CharField(max_length=120)
    requested_by_user_id = models.UUIDField()
    amount_satang = models.BigIntegerField()
    bank_account_label = models.CharField(max_length=160)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=PayoutRequestStatus.PENDING.value,
    )
    admin_notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "payout_requests"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["store_id", "status"],
                name="idx_payout_req_store_status",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_satang__gt=0),
                name="payout_requests_amount_positive_check",
            ),
        ]
