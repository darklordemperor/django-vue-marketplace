"""DI container for the notifications bounded context."""

from collections.abc import AsyncIterator
from uuid import UUID

from apps.notifications.application.use_cases import (
    EnqueueOutboxNotificationUseCase,
    ListUserNotificationsQuery,
    MarkAllNotificationsReadUseCase,
    MarkNotificationReadUseCase,
    ProcessOutboxEventUseCase,
    RedeliverOutboxEventsUseCase,
    RetryUnsentEmailsUseCase,
    SendNotificationEmailUseCase,
)
from apps.notifications.infrastructure.adapters.accounts_adapter import (
    NotificationRecipientAdapter,
)
from apps.notifications.infrastructure.live_updates import RedisLiveUpdates, live_event_stream
from apps.notifications.infrastructure.mailer import DjangoNotificationMailer
from apps.notifications.infrastructure.persistence.repositories import (
    DjangoNotificationRepository,
)
from apps.notifications.infrastructure.tasks import CeleryEmailQueue, TransactionalOutboxDispatcher
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class NotificationsContainer:
    """Factory wiring infrastructure adapters into notifications use cases & queries."""

    @staticmethod
    def enqueue_outbox_notification_use_case() -> EnqueueOutboxNotificationUseCase:
        return EnqueueOutboxNotificationUseCase(
            notification_repo=DjangoNotificationRepository(),
            dispatcher=TransactionalOutboxDispatcher(),
        )

    @staticmethod
    def process_outbox_event_use_case() -> ProcessOutboxEventUseCase:
        return ProcessOutboxEventUseCase(
            uow=DjangoUnitOfWork(),
            notification_repo=DjangoNotificationRepository(),
            email_queue=CeleryEmailQueue(),
            live_updates=RedisLiveUpdates(),
        )

    @staticmethod
    def send_notification_email_use_case() -> SendNotificationEmailUseCase:
        return SendNotificationEmailUseCase(
            notification_repo=DjangoNotificationRepository(),
            recipients=NotificationRecipientAdapter(),
            mailer=DjangoNotificationMailer(),
        )

    @staticmethod
    def retry_unsent_emails_use_case() -> RetryUnsentEmailsUseCase:
        return RetryUnsentEmailsUseCase(
            notification_repo=DjangoNotificationRepository(),
            send_email=NotificationsContainer.send_notification_email_use_case(),
        )

    @staticmethod
    def redeliver_outbox_events_use_case() -> RedeliverOutboxEventsUseCase:
        return RedeliverOutboxEventsUseCase(
            notification_repo=DjangoNotificationRepository(),
            process_event=NotificationsContainer.process_outbox_event_use_case(),
        )

    @staticmethod
    def live_event_stream(user_id: UUID, *, until: float) -> AsyncIterator[bytes]:
        return live_event_stream(user_id, until=until)

    @staticmethod
    def list_user_notifications_query() -> ListUserNotificationsQuery:
        return ListUserNotificationsQuery(notification_repo=DjangoNotificationRepository())

    @staticmethod
    def mark_notification_read_use_case() -> MarkNotificationReadUseCase:
        return MarkNotificationReadUseCase(
            uow=DjangoUnitOfWork(),
            notification_repo=DjangoNotificationRepository(),
        )

    @staticmethod
    def mark_all_notifications_read_use_case() -> MarkAllNotificationsReadUseCase:
        return MarkAllNotificationsReadUseCase(
            uow=DjangoUnitOfWork(),
            notification_repo=DjangoNotificationRepository(),
        )
