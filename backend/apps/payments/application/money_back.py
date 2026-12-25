"""Returns money through the provider that collected it."""

import uuid

from apps.payments.application.ports import RefundQueuePort
from apps.payments.domain.entities import PaymentTransaction
from apps.payments.domain.repositories import GatewayRefundRepository
from apps.payments.domain.value_objects import PaymentProvider


def new_refund_reference(provider: str) -> str:
    """Our own reference for a refund row; the provider assigns its id later."""
    prefix = "MOCKREF" if provider == PaymentProvider.MOCK else "REFUND"
    return f"{prefix}-{uuid.uuid7().hex[-10:].upper()}"


class GatewayMoneyBack:
    """Saves a refund in the current transaction; a worker sends it after the commit.

    The provider is never called while the order is locked, and a refund cannot be lost if
    the provider or the queue is down.
    """

    def __init__(self, *, refund_repo: GatewayRefundRepository, queue: RefundQueuePort) -> None:
        self._refund_repo = refund_repo
        self._queue = queue

    def send(self, payment: PaymentTransaction, amount_satang: int, idempotency_key: str) -> None:
        if payment.provider == PaymentProvider.MOCK:
            return
        refund_id = self._refund_repo.create(
            payment_reference=payment.provider_reference,
            amount_satang=amount_satang,
            idempotency_key=idempotency_key,
        )
        self._queue.queue_after_commit(refund_id)
