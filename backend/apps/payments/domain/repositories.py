"""Domain repository contract for PaymentTransaction aggregates."""

from typing import Protocol
from uuid import UUID

from apps.payments.domain.entities import PaymentTransaction
from apps.payments.domain.value_objects import PaymentStatus


class PaymentRepository(Protocol):
    """Persistence contract for payment transactions."""

    def get_by_idempotency_key(self, idempotency_key: str) -> PaymentTransaction | None: ...

    def get_succeeded_for_order_for_update(
        self,
        order_id: UUID,
    ) -> PaymentTransaction | None: ...

    def create_transaction(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID,
        amount_satang: int,
        currency: str,
        provider: str,
        provider_reference: str,
        idempotency_key: str,
        status: PaymentStatus,
        failure_reason: str,
    ) -> PaymentTransaction: ...

    def save_status(self, payment: PaymentTransaction) -> PaymentTransaction: ...

    def list_for_order(self, order_id: UUID) -> tuple[PaymentTransaction, ...]: ...
