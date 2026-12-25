"""Celery tasks sending refunds, and the queue adapter that starts them."""

from uuid import UUID

from celery import shared_task
from django.db import transaction

from shared_kernel.infrastructure.task_queue import enqueue_or_leave_for_sweeper


@shared_task(name="payments.send_gateway_refund")
def send_gateway_refund_task(refund_id: str) -> None:
    from apps.payments.container import PaymentsContainer

    PaymentsContainer.send_gateway_refund_use_case().execute(UUID(refund_id))


@shared_task(name="payments.retry_unsent_refunds")
def retry_unsent_refunds_task() -> int:
    """Periodic task resending refunds the provider or the queue missed."""
    from apps.payments.container import PaymentsContainer

    return PaymentsContainer.send_gateway_refund_use_case().retry_unsent()


class CeleryRefundQueue:
    """RefundQueuePort backed by Celery."""

    def queue_after_commit(self, refund_id: UUID) -> None:
        transaction.on_commit(
            lambda: enqueue_or_leave_for_sweeper(send_gateway_refund_task, str(refund_id)),
            robust=True,
        )
