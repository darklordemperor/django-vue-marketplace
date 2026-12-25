"""Domain repository contract for PaymentTransaction aggregates."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from apps.payments.domain.entities import GatewayRefund, PaymentTransaction
from apps.payments.domain.value_objects import GatewayRefundStatus, PaymentStatus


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


class GatewayRefundRepository(Protocol):
    """Persistence contract for refunds sent through the payment provider."""

    def create(
        self, *, payment_reference: str, amount_satang: int, idempotency_key: str
    ) -> UUID: ...

    def get(self, refund_id: UUID) -> GatewayRefund | None: ...

    def record_attempt(
        self,
        *,
        refund_id: UUID,
        status: GatewayRefundStatus,
        provider_refund_id: str = "",
        error: str = "",
    ) -> None: ...

    def list_unsent_ids(self, *, created_before: datetime) -> tuple[UUID, ...]: ...
