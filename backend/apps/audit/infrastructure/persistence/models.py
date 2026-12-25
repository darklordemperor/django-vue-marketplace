"""PostgreSQL model for the admin history."""

import uuid

from django.db import models

from apps.audit.domain.entities import AuditAction
from shared_kernel.infrastructure.models import PostgresUUIDv7


class AuditEntryModel(models.Model):
    """Append-only: a trigger (migration 0002) refuses every UPDATE and DELETE.

    The actor is not a foreign key, because deleting an account may not change the history.
    """

    id = models.UUIDField(
        primary_key=True, default=uuid.uuid7, db_default=PostgresUUIDv7(), editable=False
    )
    created_at = models.DateTimeField(auto_now_add=True)
    actor_user_id = models.UUIDField()
    actor_email = models.EmailField()
    action = models.CharField(max_length=40, choices=[(a.value, a.value) for a in AuditAction])
    target_id = models.UUIDField(null=True)
    target_label = models.CharField(max_length=200)
    amount_satang = models.BigIntegerField(null=True)
    note = models.TextField(blank=True, default="")
    request_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "audit_entries"
        # UUIDv7 ids follow the time, so the primary key is also the index for this order
        ordering = ("-id",)
