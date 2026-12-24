"""Cross-module outbound port connecting payments to orders."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class OrderPaymentSnapshot:
    """Minimal order summary read across the PaymentOrderPort."""

    order_id: UUID
    order_number: str
    buyer_user_id: UUID
    status: str
    total_satang: int
    currency: str


class PaymentOrderPort(Protocol):
    """Port reading order payment details and invoking paid/refund transitions."""

    def get_order_snapshot(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID | None = None,
    ) -> OrderPaymentSnapshot: ...

    def mark_order_paid(self, *, order_id: UUID) -> None: ...

    def refund_paid_order(self, *, order_id: UUID, actor_user_id: UUID) -> None: ...
