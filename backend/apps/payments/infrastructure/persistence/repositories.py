"""PostgreSQL 18 Django ORM implementation of PaymentRepository."""

from datetime import datetime
from uuid import UUID

from django.db.models import F
from django.utils import timezone

from apps.payments.domain.entities import GatewayRefund, PaymentTransaction
from apps.payments.domain.exceptions import PaymentNotFoundError
from apps.payments.domain.value_objects import GatewayRefundStatus, PaymentStatus
from apps.payments.infrastructure.persistence.mappers import PaymentMapper
from apps.payments.infrastructure.persistence.models import (
    GatewayRefundModel,
    PaymentTransactionModel,
)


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


class DjangoGatewayRefundRepository:
    """Concrete GatewayRefundRepository backed by PostgreSQL 18."""

    def create(self, *, payment_reference: str, amount_satang: int, idempotency_key: str) -> UUID:
        record = GatewayRefundModel.objects.create(
            payment_reference=payment_reference,
            amount_satang=amount_satang,
            idempotency_key=idempotency_key,
        )
        return UUID(str(record.id))

    def get(self, refund_id: UUID) -> GatewayRefund | None:
        record = GatewayRefundModel.objects.filter(id=refund_id).first()
        if record is None:
            return None
        return GatewayRefund(
            id=record.id,
            payment_reference=record.payment_reference,
            amount_satang=int(record.amount_satang),
            idempotency_key=record.idempotency_key,
            status=GatewayRefundStatus(record.status),
            created_at=record.created_at,
        )

    def record_attempt(
        self,
        *,
        refund_id: UUID,
        status: GatewayRefundStatus,
        provider_refund_id: str = "",
        error: str = "",
    ) -> None:
        # A slower duplicate run must not undo a refund that was already sent
        GatewayRefundModel.objects.filter(id=refund_id).exclude(
            status=GatewayRefundStatus.SENT.value
        ).update(
            status=status.value,
            provider_refund_id=provider_refund_id,
            last_error=error[:255],
            attempts=F("attempts") + 1,
            updated_at=timezone.now(),
        )

    def list_unsent_ids(self, *, created_before: datetime) -> tuple[UUID, ...]:
        return tuple(
            GatewayRefundModel.objects.filter(
                status=GatewayRefundStatus.PENDING.value,
                created_at__lt=created_before,
            )
            .order_by("created_at")
            .values_list("id", flat=True)[:100]
        )
