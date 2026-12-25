"""Use cases for paying on, and refunding through, a hosted payment provider."""

import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

from apps.payments.application.money_back import GatewayMoneyBack
from apps.payments.application.ports import (
    GatewayCheckout,
    OrderPaymentSnapshot,
    PaymentGatewayPort,
    PaymentOrderPort,
    RefundQueuePort,
)
from apps.payments.domain.exceptions import OrderNotPayableError, PaymentGatewayError
from apps.payments.domain.repositories import GatewayRefundRepository, PaymentRepository
from apps.payments.domain.value_objects import GatewayRefundStatus, PaymentStatus
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import NotFoundDomainError

logger = logging.getLogger(__name__)


class StartGatewayCheckoutUseCase:
    """Opens the provider's payment page for an unpaid order the buyer owns."""

    def __init__(self, *, order_port: PaymentOrderPort, gateway: PaymentGatewayPort) -> None:
        self._order_port = order_port
        self._gateway = gateway

    def execute(self, *, buyer_user_id: UUID, order_id: UUID) -> str:
        order = self._order_port.get_order_snapshot(order_id=order_id, buyer_user_id=buyer_user_id)
        if order.status != "pending_payment":
            raise OrderNotPayableError(
                f"Order {order.order_number} is currently '{order.status}' "
                "and cannot accept a new payment."
            )
        return self._gateway.create_checkout(order)


class RecordGatewayPaymentUseCase:
    """Applies a payment the provider confirmed. Safe to repeat for the same payment.

    A buyer can pay after the order expired, was cancelled, or was already paid, because the
    provider's page stays open longer than the stock is held. Such money is sent back.
    """

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        payment_repo: PaymentRepository,
        order_port: PaymentOrderPort,
        gateway: PaymentGatewayPort,
        money_back: GatewayMoneyBack,
    ) -> None:
        self._uow = uow
        self._payment_repo = payment_repo
        self._order_port = order_port
        self._gateway = gateway
        self._money_back = money_back

    def from_webhook(self, *, payload: bytes, signature: str) -> None:
        checkout = self._gateway.read_webhook(payload=payload, signature=signature)
        if checkout is not None:
            self._record(checkout)

    def from_return_page(self, *, buyer_user_id: UUID, checkout_id: str) -> None:
        """Ask the provider directly, for when the buyer is back before the webhook."""
        checkout = self._gateway.fetch_checkout(checkout_id)
        if checkout is None:
            raise NotFoundDomainError("Payment was not found.")
        self._order_port.get_order_snapshot(
            order_id=checkout.order_id, buyer_user_id=buyer_user_id
        )
        self._record(checkout)

    def _record(self, checkout: GatewayCheckout) -> None:
        if not checkout.is_paid:
            return
        with self._uow:
            try:
                order = self._order_port.get_order_snapshot(
                    order_id=checkout.order_id, for_update=True
                )
            except NotFoundDomainError:
                # Another environment may share the provider account, so leave the money alone
                logger.warning("Payment %s is for an unknown order", checkout.payment_reference)
                return
            key = f"{self._gateway.name}:{checkout.payment_reference}"
            if self._payment_repo.get_by_idempotency_key(key) is not None:
                return

            problem = _why_not_accepted(order, checkout)
            payment = self._payment_repo.create_transaction(
                order_id=order.order_id,
                buyer_user_id=order.buyer_user_id,
                amount_satang=checkout.amount_satang,
                currency=checkout.currency,
                provider=self._gateway.name,
                provider_reference=checkout.payment_reference,
                idempotency_key=key,
                status=PaymentStatus.FAILED if problem else PaymentStatus.SUCCEEDED,
                failure_reason=problem,
            )
            if problem:
                self._money_back.send(
                    payment, payment.amount_satang, f"unaccepted-payment:{payment.id}"
                )
            else:
                self._order_port.mark_order_paid(order_id=order.order_id)


def _why_not_accepted(order: OrderPaymentSnapshot, checkout: GatewayCheckout) -> str:
    if order.status != "pending_payment":
        return "Paid after the order was closed or already paid. Your money is being returned."
    if (checkout.amount_satang, checkout.currency) != (order.total_satang, order.currency):
        return "The order total changed before payment. Your money is being returned."
    return ""


class SendGatewayRefundUseCase:
    """Worker side: sends one saved refund to the provider."""

    # The provider forgets repeated-request keys after 24 hours; a later retry could pay twice
    RETRY_FOR = timedelta(hours=23)
    WAIT_BEFORE_RETRY = timedelta(minutes=2)

    def __init__(
        self,
        *,
        refund_repo: GatewayRefundRepository,
        gateway: PaymentGatewayPort,
        queue: RefundQueuePort,
    ) -> None:
        self._refund_repo = refund_repo
        self._gateway = gateway
        self._queue = queue

    def execute(self, refund_id: UUID) -> None:
        refund = self._refund_repo.get(refund_id)
        if refund is None or refund.status != GatewayRefundStatus.PENDING:
            return
        is_too_old = datetime.now(UTC) - refund.created_at > self.RETRY_FOR
        if is_too_old:
            self._give_up(refund_id, "Not sent within 23 hours")
            return
        try:
            provider_refund_id = self._gateway.refund(
                payment_reference=refund.payment_reference,
                amount_satang=refund.amount_satang,
                idempotency_key=refund.idempotency_key,
            )
        except PaymentGatewayError as exc:
            if not exc.is_retryable:
                self._give_up(refund_id, exc.reason)
                return
            logger.warning("Refund %s will be retried: %s", refund_id, exc.reason)
            self._refund_repo.record_attempt(
                refund_id=refund_id, status=GatewayRefundStatus.PENDING, error=exc.reason
            )
            return
        self._refund_repo.record_attempt(
            refund_id=refund_id,
            status=GatewayRefundStatus.SENT,
            provider_refund_id=provider_refund_id,
        )

    def retry_unsent(self) -> int:
        refund_ids = self._refund_repo.list_unsent_ids(
            created_before=datetime.now(UTC) - self.WAIT_BEFORE_RETRY
        )
        for refund_id in refund_ids:
            self._queue.queue_after_commit(refund_id)
        return len(refund_ids)

    def _give_up(self, refund_id: UUID, reason: str) -> None:
        logger.error("Refund %s needs a person to send it by hand: %s", refund_id, reason)
        self._refund_repo.record_attempt(
            refund_id=refund_id, status=GatewayRefundStatus.FAILED, error=reason
        )
