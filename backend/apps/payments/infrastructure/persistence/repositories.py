"""PostgreSQL 18 Django ORM implementation of PaymentRepository."""

from uuid import UUID

from apps.payments.domain.entities import PaymentTransaction
from apps.payments.domain.exceptions import PaymentNotFoundError
from apps.payments.domain.value_objects import PaymentStatus
from apps.payments.infrastructure.persistence.mappers import PaymentMapper
from apps.payments.infrastructure.persistence.models import PaymentTransactionModel


class DjangoPaymentRepository:
    """Concrete PaymentRepository backed by PostgreSQL 18."""

    def get_by_idempotency_key(self, idempotency_key: str) -> PaymentTransaction | None:
        record = PaymentTransactionModel.objects.filter(
            idempotency_key=idempotency_key
        ).first()
        return PaymentMapper.to_domain(record) if record is not None else None

    def get_succeeded_for_order_for_update(
        self,
        order_id: UUID,
    ) -> PaymentTransaction | None:
        record = (
            PaymentTransactionModel.objects.select_for_update()
            .filter(order_id=order_id, status=PaymentStatus.SUCCEEDED.value)
            .first()
        )
        return PaymentMapper.to_domain(record) if record is not None else None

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
    ) -> PaymentTransaction:
        record = PaymentTransactionModel.objects.create(
            order_id=order_id,
            buyer_user_id=buyer_user_id,
            amount_satang=amount_satang,
            currency=currency,
            provider=provider,
            provider_reference=provider_reference,
            idempotency_key=idempotency_key,
            status=status.value,
            failure_reason=failure_reason,
        )
        return PaymentMapper.to_domain(record)

    def save_status(self, payment: PaymentTransaction) -> PaymentTransaction:
        updated = PaymentTransactionModel.objects.filter(id=payment.id).update(
            status=payment.status.value
        )
        if updated == 0:
            raise PaymentNotFoundError()
        reloaded = PaymentTransactionModel.objects.get(id=payment.id)
        return PaymentMapper.to_domain(reloaded)

    def list_for_order(self, order_id: UUID) -> tuple[PaymentTransaction, ...]:
        qs = PaymentTransactionModel.objects.filter(order_id=order_id).order_by("-created_at")
        return tuple(PaymentMapper.to_domain(rec) for rec in qs)
