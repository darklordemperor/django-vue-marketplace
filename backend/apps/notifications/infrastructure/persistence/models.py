"""PostgreSQL 18 ORM models for outbox_events and notifications."""

from django.db import models

from apps.notifications.domain.entities import EmailStatus, OutboxStatus
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class OutboxEventModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 transactional outbox table written atomically with domain writes."""

    STATUS_CHOICES = [(s.value, s.name.title()) for s in OutboxStatus]

    topic = models.CharField(max_length=80)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=OutboxStatus.PENDING.value,
    )
    attempts = models.PositiveIntegerField(default=0)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "outbox_events"
        ordering = ("created_at",)
        indexes = [
            models.Index(
                fields=["status", "created_at"],
                name="idx_outbox_status_created",
            ),
        ]


class NotificationModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 notifications table for in-app header bell delivery."""

    recipient_user_id = models.UUIDField()
    category = models.CharField(max_length=40, default="order")
    title = models.CharField(max_length=160)
    body = models.TextField()
    action_url = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = "notifications"
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["recipient_user_id", "is_read", "created_at"],
                name="idx_notif_recipient_read",
            ),
        ]


class NotificationEmailModel(UUIDv7TimestampedModel):
    """Emails to send, saved with their notification so none is lost while mail is down."""

    notification = models.OneToOneField(
        NotificationModel, on_delete=models.CASCADE, related_name="email"
    )
    status = models.CharField(
        max_length=20,
        choices=[(s.value, s.name.title()) for s in EmailStatus],
        default=EmailStatus.PENDING.value,
    )
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField()
    last_error = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "notification_emails"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["status", "next_attempt_at"], name="idx_notif_emails_due"),
        ]
