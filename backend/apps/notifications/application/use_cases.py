"""Application DTOs and use cases for Transactional Outbox & In-App Notifications."""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from apps.notifications.application.ports import (
    EmailQueuePort,
    EmailRefusedError,
    EmailUnavailableError,
    LiveUpdatesPort,
    NotificationMailerPort,
    OutboxDispatcherPort,
    RecipientPort,
)
from apps.notifications.domain.entities import EmailStatus, Notification, OutboxStatus
from apps.notifications.domain.repositories import NotificationRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import NotFoundDomainError

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class NotificationResult:
    """Wire-ready notification item."""

    id: UUID
    category: str
    title: str
    body: str
    action_url: str
    is_read: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, entity: Notification) -> NotificationResult:
        return cls(
            id=entity.id,
            category=entity.category,
            title=entity.title,
            body=entity.body,
            action_url=entity.action_url,
            is_read=entity.is_read,
            created_at=entity.created_at,
        )


@dataclass(frozen=True, slots=True)
class NotificationFeedResult:
    """Header bell payload with unread count and recent notifications."""

    unread_count: int
    items: tuple[NotificationResult, ...]


class EnqueueOutboxNotificationUseCase:
    """Persists an OutboxEvent in the current transaction and schedules post-commit dispatch."""

    def __init__(
        self,
        *,
        notification_repo: NotificationRepository,
        dispatcher: OutboxDispatcherPort,
    ) -> None:
        self._repo = notification_repo
        self._dispatcher = dispatcher

    def execute(
        self,
        *,
        topic: str,
        recipient_user_id: UUID,
        category: str,
        title: str,
        body: str,
        action_url: str = "",
        send_email: bool = False,
    ) -> UUID:
        event = self._repo.create_outbox_event(
            topic=topic,
            payload={
                "recipient_user_id": str(recipient_user_id),
                "category": category,
                "title": title,
                "body": body,
                "action_url": action_url,
                "send_email": send_email,
            },
        )
        self._dispatcher.dispatch_after_commit(event.id)
        return event.id


class ProcessOutboxEventUseCase:
    """Idempotent Celery worker use case materializing a pending OutboxEvent into a Notification."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        notification_repo: NotificationRepository,
        email_queue: EmailQueuePort,
        live_updates: LiveUpdatesPort,
    ) -> None:
        self._uow = uow
        self._repo = notification_repo
        self._email_queue = email_queue
        self._live_updates = live_updates

    def execute(self, event_id: UUID) -> bool:
        with self._uow:
            event = self._repo.get_outbox_for_update(event_id)
            if event is None or event.status == OutboxStatus.PROCESSED:
                return False
            payload = event.payload
            recipient_raw = str(payload.get("recipient_user_id", ""))
            if not recipient_raw:
                self._repo.mark_outbox_failed(event.id)
                return False
            notification = self._repo.create_notification(
                recipient_user_id=UUID(recipient_raw),
                category=str(payload.get("category", "system")),
                title=str(payload.get("title", "Marketplace Update")),
                body=str(payload.get("body", "")),
                action_url=str(payload.get("action_url", "")),
            )
            self._live_updates.announce_after_commit(notification.recipient_user_id)
            if payload.get("send_email") is True:
                self._email_queue.queue_after_commit(self._repo.create_email(notification.id))
            self._repo.mark_outbox_processed(event.id)
            return True


class RedeliverOutboxEventsUseCase:
    """Delivers events whose first attempt was lost or failed, giving up after a few tries."""

    WAIT_BEFORE_RETRY = timedelta(minutes=1)
    MAX_ATTEMPTS = 5
    BATCH_LIMIT = 200

    def __init__(
        self,
        *,
        notification_repo: NotificationRepository,
        process_event: ProcessOutboxEventUseCase,
    ) -> None:
        self._repo = notification_repo
        self._process_event = process_event

    def execute(self) -> int:
        delivered = 0
        for event_id in self._repo.list_undelivered_outbox_ids(
            created_before=datetime.now(UTC) - self.WAIT_BEFORE_RETRY,
            max_attempts=self.MAX_ATTEMPTS,
            limit=self.BATCH_LIMIT,
        ):
            try:
                delivered += self._process_event.execute(event_id)
            except Exception:
                # One broken event must not hold back the others
                logger.exception("Outbox event %s could not be delivered", event_id)
                self._repo.mark_outbox_failed(event_id)
        return delivered


class SendNotificationEmailUseCase:
    """Sends one saved email. A mail server that is down gets about five hours to come back.

    If the worker dies between sending and saving, the email goes out a second time. That is
    better than a buyer never hearing about a payment.
    """

    MAX_ATTEMPTS = 7
    FIRST_WAIT = timedelta(minutes=5)

    def __init__(
        self,
        *,
        notification_repo: NotificationRepository,
        recipients: RecipientPort,
        mailer: NotificationMailerPort,
    ) -> None:
        self._repo = notification_repo
        self._recipients = recipients
        self._mailer = mailer

    def execute(self, email_id: UUID) -> bool:
        now = datetime.now(UTC)
        email = self._repo.claim_email(email_id, now=now, next_attempt_at=now + self.FIRST_WAIT)
        if email is None:
            return False
        recipient = self._recipients.get_recipient(email.notification.recipient_user_id)
        if recipient is None:
            self._repo.save_email_result(
                email_id, status=EmailStatus.FAILED, last_error="No active account"
            )
            return False
        try:
            self._mailer.send(recipient, email.notification)
        except EmailRefusedError as exc:
            self._repo.save_email_result(email_id, status=EmailStatus.FAILED, last_error=str(exc))
            return False
        except EmailUnavailableError as exc:
            logger.warning("Email %s not sent, attempt %s: %s", email_id, email.attempts, exc)
            give_up = email.attempts >= self.MAX_ATTEMPTS
            self._repo.save_email_result(
                email_id,
                status=EmailStatus.FAILED if give_up else EmailStatus.PENDING,
                # 5, 10, 20, 40, 80, 160 minutes
                next_attempt_at=now + self.FIRST_WAIT * 2 ** (email.attempts - 1),
                last_error=str(exc),
            )
            return False
        self._repo.save_email_result(email_id, status=EmailStatus.SENT)
        return True


class RetryUnsentEmailsUseCase:
    """Sends emails whose first attempt was lost or failed."""

    BATCH_LIMIT = 100

    def __init__(
        self,
        *,
        notification_repo: NotificationRepository,
        send_email: SendNotificationEmailUseCase,
    ) -> None:
        self._repo = notification_repo
        self._send_email = send_email

    def execute(self) -> int:
        due = self._repo.list_due_email_ids(now=datetime.now(UTC), limit=self.BATCH_LIMIT)
        return sum(self._send_email.execute(email_id) for email_id in due)


class ListUserNotificationsQuery:
    """Returns recent notifications and total unread count for the authenticated user."""

    def __init__(self, *, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def execute(self, user_id: UUID) -> NotificationFeedResult:
        items, unread = self._repo.list_for_user(user_id)
        return NotificationFeedResult(
            unread_count=unread,
            items=tuple(NotificationResult.from_entity(n) for n in items),
        )


class MarkNotificationReadUseCase:
    """Marks a single owned notification as read."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        notification_repo: NotificationRepository,
    ) -> None:
        self._uow = uow
        self._repo = notification_repo

    def execute(self, *, user_id: UUID, notification_id: UUID) -> None:
        with self._uow:
            ok = self._repo.mark_read(user_id=user_id, notification_id=notification_id)
        if not ok:
            raise NotFoundDomainError("Notification was not found.")


class MarkAllNotificationsReadUseCase:
    """Marks all unread notifications for the authenticated user as read."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        notification_repo: NotificationRepository,
    ) -> None:
        self._uow = uow
        self._repo = notification_repo

    def execute(self, user_id: UUID) -> int:
        with self._uow:
            return self._repo.mark_all_read(user_id=user_id)
