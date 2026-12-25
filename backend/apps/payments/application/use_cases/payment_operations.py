"""Use cases for idempotent mock payment settlement and atomic order refunds."""

import uuid
from uuid import UUID

from apps.payments.application.dto import (
    PaymentTransactionResult,
    ProcessMockPaymentCommand,
    RefundOrderPaymentCommand,
)
from apps.payments.application.money_back import GatewayMoneyBack, new_refund_reference
from apps.payments.application.ports import PaymentOrderPort
from apps.payments.domain.exceptions import (
    DuplicatePaymentIdempotencyMismatchError,
    OrderNotPayableError,
    PaymentNotFoundError,
)
from apps.payments.domain.repositories import PaymentRepository
from apps.payments.domain.value_objects import (
    MockPaymentOutcome,
    PaymentProvider,
    PaymentStatus,
)
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class ProcessMockPaymentUseCase:
    """Settles or fails a payment idempotently and commits order/stock on success."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        payment_repo: PaymentRepository,
        order_port: PaymentOrderPort,
    ) -> None:
        self._uow = uow
        self._payment_repo = payment_repo
        self._order_port = order_port

    def execute(self, cmd: ProcessMockPaymentCommand) -> PaymentTransactionResult:
        cleaned_key = cmd.idempotency_key.strip()
        if len(cleaned_key) < 6 or len(cleaned_key) > 120:
            raise ValidationDomainError("idempotency_key must be 6-120 characters.")

        with self._uow:
            # Locked first, so a repeated request waits and then finds the first one's result
            order_snap = self._order_port.get_order_snapshot(
                order_id=cmd.order_id,
                buyer_user_id=cmd.buyer_user_id,
                for_update=True,
            )
            existing = self._payment_repo.get_by_idempotency_key(cleaned_key)
            if existing is not None:
                if (
                    existing.order_id != cmd.order_id
                    or existing.buyer_user_id != cmd.buyer_user_id
                ):
                    raise DuplicatePaymentIdempotencyMismatchError()
                return PaymentTransactionResult.from_entity(existing)

            if order_snap.status != "pending_payment":
                raise OrderNotPayableError(
                    f"Order {order_snap.order_number} is currently '{order_snap.status}' "
                    "and cannot accept a new payment."
                )

            ref_code = f"MOCKPAY-{uuid.uuid7().hex[-10:].upper()}"
            if cmd.simulate_outcome == MockPaymentOutcome.FAIL:
                failed_tx = self._payment_repo.create_transaction(
                    order_id=order_snap.order_id,
                    buyer_user_id=cmd.buyer_user_id,
                    amount_satang=order_snap.total_satang,
                    currency=order_snap.currency,
                    provider="mock_gateway",
                    provider_reference=ref_code,
                    idempotency_key=cleaned_key,
                    status=PaymentStatus.FAILED,
                    failure_reason="Simulated card issuer decline",
                )
                return PaymentTransactionResult.from_entity(failed_tx)

            succeeded_tx = self._payment_repo.create_transaction(
                order_id=order_snap.order_id,
                buyer_user_id=cmd.buyer_user_id,
                amount_satang=order_snap.total_satang,
                currency=order_snap.currency,
                provider="mock_gateway",
                provider_reference=ref_code,
                idempotency_key=cleaned_key,
                status=PaymentStatus.SUCCEEDED,
                failure_reason="",
            )
            self._order_port.mark_order_paid(order_id=order_snap.order_id)

        return PaymentTransactionResult.from_entity(succeeded_tx)


class RefundOrderPaymentUseCase:
    """Refunds what is still owed on a paid order and restocks it in one transaction."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        payment_repo: PaymentRepository,
        order_port: PaymentOrderPort,
        money_back: GatewayMoneyBack,
    ) -> None:
        self._uow = uow
        self._payment_repo = payment_repo
        self._order_port = order_port
        self._money_back = money_back

    def execute(self, cmd: RefundOrderPaymentCommand) -> PaymentTransactionResult:
        buyer_check = cmd.actor_user_id if cmd.enforce_buyer_ownership else None
        self._order_port.get_order_snapshot(
            order_id=cmd.order_id,
            buyer_user_id=buyer_check,
        )

        with self._uow:
            tx = self._payment_repo.get_succeeded_for_order_for_update(cmd.order_id)
            if tx is None:
                raise PaymentNotFoundError()
            self._order_port.refund_paid_order(
                order_id=cmd.order_id,
                actor_user_id=cmd.actor_user_id,
            )
            # Read after refund_paid_order has locked the order, so no partial refund is missed
            already_refunded = sum(
                t.amount_satang
                for t in self._payment_repo.list_for_order(cmd.order_id)
                if t.status == PaymentStatus.REFUNDED
            )
            if already_refunded == 0:
                refunded_tx = self._payment_repo.save_status(tx.mark_refunded())
                self._money_back.send(tx, tx.amount_satang, f"full-refund:{tx.id}")
            else:
                refunded_tx = self._payment_repo.create_transaction(
                    order_id=tx.order_id,
                    buyer_user_id=tx.buyer_user_id,
                    amount_satang=tx.amount_satang - already_refunded,
                    currency=tx.currency,
                    provider=tx.provider,
                    provider_reference=new_refund_reference(tx.provider),
                    idempotency_key=f"remaining-refund:{tx.id}",
                    status=PaymentStatus.REFUNDED,
                    failure_reason="Refund of the remaining balance after partial refunds",
                )
                self._money_back.send(tx, refunded_tx.amount_satang, refunded_tx.idempotency_key)

        return PaymentTransactionResult.from_entity(refunded_tx)


class ListOrderPaymentsQuery:
    """Lists payment transaction history for an order owned by the buyer."""

    def __init__(
        self,
        *,
        payment_repo: PaymentRepository,
        order_port: PaymentOrderPort,
    ) -> None:
        self._payment_repo = payment_repo
        self._order_port = order_port

    def execute(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID,
    ) -> tuple[PaymentTransactionResult, ...]:
        self._order_port.get_order_snapshot(order_id=order_id, buyer_user_id=buyer_user_id)
        txs = self._payment_repo.list_for_order(order_id)
        return tuple(PaymentTransactionResult.from_entity(t) for t in txs)


class IssueSubOrderPartialRefundUseCase:
    """Records an idempotent partial refund transaction for a single cancelled SellerSubOrder."""

    def __init__(self, *, payment_repo: PaymentRepository, money_back: GatewayMoneyBack) -> None:
        self._payment_repo = payment_repo
        self._money_back = money_back

    def execute(
        self,
        *,
        order_id: UUID,
        sub_order_id: UUID,
        buyer_user_id: UUID,
        amount_satang: int,
        currency: str = "THB",
    ) -> PaymentTransactionResult:
        idem_key = f"partial-refund:{sub_order_id}"
        existing = self._payment_repo.get_by_idempotency_key(idem_key)
        if existing is not None:
            return PaymentTransactionResult.from_entity(existing)

        paid = next(
            (
                t
                for t in self._payment_repo.list_for_order(order_id)
                if t.status == PaymentStatus.SUCCEEDED
            ),
            None,
        )
        provider = paid.provider if paid is not None else PaymentProvider.MOCK.value
        refund_tx = self._payment_repo.create_transaction(
            order_id=order_id,
            buyer_user_id=buyer_user_id,
            amount_satang=max(1, amount_satang),
            currency=currency,
            provider=provider,
            provider_reference=new_refund_reference(provider),
            idempotency_key=idem_key,
            status=PaymentStatus.REFUNDED,
            failure_reason=f"Partial refund for cancelled sub-order {sub_order_id}",
        )
        if paid is not None:
            self._money_back.send(paid, refund_tx.amount_satang, idem_key)
        return PaymentTransactionResult.from_entity(refund_tx)
