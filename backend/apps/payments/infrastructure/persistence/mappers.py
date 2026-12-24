"""ORM <-> Domain Entity mapper for PaymentTransaction."""

from apps.payments.domain.entities import PaymentTransaction
from apps.payments.domain.value_objects import PaymentStatus
from apps.payments.infrastructure.persistence.models import PaymentTransactionModel


class PaymentMapper:
    """Translates PaymentTransactionModel rows into PaymentTransaction entities."""

    @staticmethod
    def to_domain(record: PaymentTransactionModel) -> PaymentTransaction:
        return PaymentTransaction(
            id=record.id,
            order_id=record.order_id,
            buyer_user_id=record.buyer_user_id,
            amount_satang=int(record.amount_satang),
            currency=record.currency,
            provider=record.provider,
            provider_reference=record.provider_reference,
            idempotency_key=record.idempotency_key,
            status=PaymentStatus(record.status),
            failure_reason=record.failure_reason,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
