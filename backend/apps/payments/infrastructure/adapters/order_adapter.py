"""Adapter bridging PaymentOrderPort to orders application layer."""

from uuid import UUID

from apps.orders.container import OrdersContainer
from apps.payments.application.ports import OrderPaymentSnapshot


class PaymentOrderAdapter:
    """Calls orders queries & lifecycle use cases without touching orders ORM models."""

    def get_order_snapshot(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID | None = None,
        for_update: bool = False,
    ) -> OrderPaymentSnapshot:
        order = OrdersContainer.get_order_for_payment_query().execute(
            order_id=order_id,
            buyer_user_id=buyer_user_id,
            for_update=for_update,
        )
        return OrderPaymentSnapshot(
            order_id=order.id,
            order_number=order.order_number,
            buyer_user_id=order.buyer_user_id,
            status=order.status.value,
            total_satang=order.total_satang,
            currency=order.currency,
            reservation_expires_at=order.reservation_expires_at,
        )

    def mark_order_paid(self, *, order_id: UUID) -> None:
        OrdersContainer.mark_order_paid_use_case().execute(order_id=order_id)

    def refund_paid_order(self, *, order_id: UUID, actor_user_id: UUID) -> None:
        OrdersContainer.refund_paid_order_use_case().execute(
            order_id=order_id,
            actor_user_id=actor_user_id,
        )
