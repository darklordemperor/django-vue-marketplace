"""Outbound ports connecting payments to orders, a payment provider, and the task queue."""

from dataclasses import dataclass
from datetime import datetime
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
    reservation_expires_at: datetime


class PaymentOrderPort(Protocol):
    """Port reading order payment details and invoking paid/refund transitions."""

    def get_order_snapshot(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID | None = None,
        for_update: bool = False,
    ) -> OrderPaymentSnapshot:
        """Read an order. `for_update` locks it so its total and status cannot change."""
        ...

    def mark_order_paid(self, *, order_id: UUID) -> None: ...

    def refund_paid_order(self, *, order_id: UUID, actor_user_id: UUID) -> None: ...


@dataclass(frozen=True, slots=True)
class GatewayCheckout:
    """What the payment provider says about one hosted checkout page."""

    order_id: UUID
    payment_reference: str
    amount_satang: int
    currency: str
    is_paid: bool


class PaymentGatewayPort(Protocol):
    """A payment provider that collects money on its own hosted page."""

    name: str

    def create_checkout(self, order: OrderPaymentSnapshot) -> str:
        """Return the address of the page where the buyer pays."""
        ...

    def fetch_checkout(self, checkout_id: str) -> GatewayCheckout | None: ...

    def read_webhook(self, *, payload: bytes, signature: str) -> GatewayCheckout | None:
        """Check the signature, then return the checkout it reports or None if irrelevant."""
        ...

    def refund(self, *, payment_reference: str, amount_satang: int, idempotency_key: str) -> str:
        """Send money back and return the provider's refund id."""
        ...


class RefundQueuePort(Protocol):
    """Hands a saved refund to a background worker once the transaction commits."""

    def queue_after_commit(self, refund_id: UUID) -> None: ...
