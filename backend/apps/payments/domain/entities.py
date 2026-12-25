"""Pure domain entity for PaymentTransaction."""

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from apps.payments.domain.value_objects import GatewayRefundStatus, PaymentStatus
from shared_kernel.domain.exceptions import ConflictDomainError


@dataclass(frozen=True, slots=True)
class PaymentTransaction:
    """Storage-neutral PaymentTransaction entity."""

    id: UUID
    order_id: UUID
    buyer_user_id: UUID
    amount_satang: int
    currency: str
    provider: str
    provider_reference: str
    idempotency_key: str
    status: PaymentStatus
    failure_reason: str
    created_at: datetime
    updated_at: datetime

    def mark_refunded(self) -> PaymentTransaction:
        """Transition a SUCCEEDED payment to REFUNDED."""
        if self.status != PaymentStatus.SUCCEEDED:
            raise ConflictDomainError(
                f"Cannot refund payment in status '{self.status.value}'."
            )
        return replace(self, status=PaymentStatus.REFUNDED)


@dataclass(frozen=True, slots=True)
class GatewayRefund:
    """Money that still has to be, or already was, sent back through the payment provider."""

    id: UUID
    payment_reference: str
    amount_satang: int
    idempotency_key: str
    status: GatewayRefundStatus
    created_at: datetime
