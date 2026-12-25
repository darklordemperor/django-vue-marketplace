"""PostgreSQL 18 Django ORM implementation of NotificationRepository."""

from datetime import UTC, datetime
from uuid import UUID

from django.db.models import F

from apps.notifications.domain.entities import (
    EmailStatus,
    Notification,
    NotificationEmail,
    OutboxEvent,
    OutboxStatus,
)
from apps.notifications.infrastructure.persistence.models import (
    NotificationEmailModel,
    NotificationModel,
    OutboxEventModel,
)


class DjangoNotificationRepository:
    """Concrete NotificationRepository backed by PostgreSQL 18."""

    @staticmethod
    def _outbox_to_domain(rec: OutboxEventModel) -> OutboxEvent:
        raw_payload = rec.payload if isinstance(rec.payload, dict) else {}
        return OutboxEvent(
            id=rec.id,
            topic=rec.topic,
            payload={str(k): v for k, v in raw_payload.items()},
            status=OutboxStatus(rec.status),
            attempts=int(rec.attempts),
            created_at=rec.created_at,
            processed_at=rec.processed_at,
        )

    @staticmethod
    def _notif_to_domain(rec: NotificationModel) -> Notification:
        return Notification(
            id=rec.id,
            recipient_user_id=rec.recipient_user_id,
            category=rec.category,
            title=rec.title,
            body=rec.body,
            action_url=rec.action_url,
            is_read=rec.is_read,
            created_at=rec.created_at,
        )

    def create_outbox_event(
        self,
        *,
        topic: str,
        payload: dict[str, object],
    ) -> OutboxEvent:
        rec = OutboxEventModel.objects.create(
            topic=topic,
            payload=payload,
            status=OutboxStatus.PENDING.value,
        )
        return self._outbox_to_domain(rec)

    def get_outbox_for_update(self, event_id: UUID) -> OutboxEvent | None:
        rec = OutboxEventModel.objects.select_for_update().filter(id=event_id).first()
        return self._outbox_to_domain(rec) if rec is not None else None

    def list_undelivered_outbox_ids(
        self, *, created_before: datetime, max_attempts: int, limit: int
    ) -> tuple[UUID, ...]:
        return tuple(
            OutboxEventModel.objects.filter(
                status__in=[OutboxStatus.PENDING.value, OutboxStatus.FAILED.value],
                created_at__lt=created_before,
                attempts__lt=max_attempts,
            )
            .order_by("created_at")
            .values_list("id", flat=True)[:limit]
        )

    def mark_outbox_processed(self, event_id: UUID) -> None:
        OutboxEventModel.objects.filter(id=event_id).update(
            status=OutboxStatus.PROCESSED.value,
            processed_at=datetime.now(UTC),
        )

    def mark_outbox_failed(self, event_id: UUID) -> None:
        rec = OutboxEventModel.objects.filter(id=event_id).first()
        if rec is not None:
            rec.attempts += 1
            rec.status = OutboxStatus.FAILED.value
            rec.save(update_fields=["attempts", "status", "updated_at"])

    def create_notification(
        self,
        *,
        recipient_user_id: UUID,
        category: str,
        title: str,
        body: str,
        action_url: str,
    ) -> Notification:
        rec = NotificationModel.objects.create(
            recipient_user_id=recipient_user_id,
            category=category,
            title=title,
            body=body,
            action_url=action_url,
            is_read=False,
        )
        return self._notif_to_domain(rec)

    def create_email(self, notification_id: UUID) -> UUID:
        email_id: UUID = NotificationEmailModel.objects.create(
            notification_id=notification_id, next_attempt_at=datetime.now(UTC)
        ).id
        return email_id

    def claim_email(
        self, email_id: UUID, *, now: datetime, next_attempt_at: datetime
    ) -> NotificationEmail | None:
        # One UPDATE decides, so two workers can never both get the same attempt
        claimed = NotificationEmailModel.objects.filter(
            id=email_id, status=EmailStatus.PENDING.value, next_attempt_at__lte=now
        ).update(attempts=F("attempts") + 1, next_attempt_at=next_attempt_at)
        if not claimed:
            return None
        rec = NotificationEmailModel.objects.select_related("notification").get(id=email_id)
        return NotificationEmail(
            id=rec.id,
            attempts=rec.attempts,
            notification=self._notif_to_domain(rec.notification),
        )

    def save_email_result(
        self,
        email_id: UUID,
        *,
        status: EmailStatus,
        next_attempt_at: datetime | None = None,
        last_error: str = "",
    ) -> None:
        rec = NotificationEmailModel.objects.get(id=email_id)
        rec.status = status.value
        rec.last_error = last_error[:255]
        if next_attempt_at is not None:
            rec.next_attempt_at = next_attempt_at
        rec.save(update_fields=["status", "last_error", "next_attempt_at", "updated_at"])

    def list_due_email_ids(self, *, now: datetime, limit: int) -> tuple[UUID, ...]:
        return tuple(
            NotificationEmailModel.objects.filter(
                status=EmailStatus.PENDING.value, next_attempt_at__lte=now
            )
            .order_by("next_attempt_at")
            .values_list("id", flat=True)[:limit]
        )

    def list_for_user(
        self,
        user_id: UUID,
        *,
        limit: int = 25,
    ) -> tuple[tuple[Notification, ...], int]:
        qs = NotificationModel.objects.filter(recipient_user_id=user_id).order_by("-created_at")
        unread = qs.filter(is_read=False).count()
        rows = tuple(self._notif_to_domain(r) for r in qs[:limit])
        return (rows, int(unread))

    def mark_read(self, *, user_id: UUID, notification_id: UUID) -> bool:
        updated = NotificationModel.objects.filter(
            id=notification_id,
            recipient_user_id=user_id,
        ).update(is_read=True)
        return bool(updated > 0)

    def mark_all_read(self, *, user_id: UUID) -> int:
        return int(
            NotificationModel.objects.filter(
                recipient_user_id=user_id,
                is_read=False,
            ).update(is_read=True)
        )
