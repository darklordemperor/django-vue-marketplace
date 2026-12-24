"""Application commands and output DTOs for payments."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.payments.domain.entities import PaymentTransaction
from apps.payments.domain.value_objects import MockPaymentOutcome, PaymentStatus


@dataclass(frozen=True, slots=True)
class ProcessMockPaymentCommand:
    """Command to execute or simulate an idempotent order payment."""

    buyer_user_id: UUID
    order_id: UUID
    idempotency_key: str
    simulate_outcome: MockPaymentOutcome = MockPaymentOutcome.SUCCEED


@dataclass(frozen=True, slots=True)
class RefundOrderPaymentCommand:
    """Command to refund a paid order and restock inventory."""

    actor_user_id: UUID
    order_id: UUID
    enforce_buyer_ownership: bool


@dataclass(frozen=True, slots=True)
class PaymentTransactionResult:
    """Read-only payment transaction DTO."""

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

    @classmethod
    def from_entity(cls, entity: PaymentTransaction) -> PaymentTransactionResult:
        return cls(
            id=entity.id,
            order_id=entity.order_id,
            buyer_user_id=entity.buyer_user_id,
            amount_satang=entity.amount_satang,
            currency=entity.currency,
            provider=entity.provider,
            provider_reference=entity.provider_reference,
            idempotency_key=entity.idempotency_key,
            status=entity.status,
            failure_reason=entity.failure_reason,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
