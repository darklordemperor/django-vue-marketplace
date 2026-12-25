"""Pure application use cases for Post-Delivery RMA / Dispute Tickets (Task 15)."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from apps.orders.application.ports import (
    OrderInventoryPort,
    OrderNotificationPort,
    OrderPaymentRefundPort,
    OrderPayoutPort,
    OrderVendorPort,
)
from apps.orders.domain.exceptions import OrderNotFoundError
from apps.orders.domain.repositories import OrderRepository
from apps.orders.domain.value_objects import FulfillmentStatus, OrderStatus
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import (
    ConflictDomainError,
    NotFoundDomainError,
    PermissionDeniedDomainError,
    ValidationDomainError,
)

OPEN_DISPUTE_STATUSES = frozenset({"open", "seller_responded"})


@dataclass(frozen=True, slots=True)
class DisputeTicketResult:
    """Wire-ready RMA / Dispute ticket snapshot."""

    id: UUID
    sub_order_id: UUID
    order_id: UUID
    order_number: str
    buyer_user_id: UUID
    store_id: UUID
    store_name: str
    status: str
    reason: str
    evidence_url: str
    seller_response: str
    admin_notes: str
    refund_amount_satang: int
    resolved_at: datetime | None
    created_at: datetime


class DisputeRepositoryPort(Protocol):
    """Persistence contract for DisputeTicketModel."""

    def get_by_id_for_update(self, dispute_id: UUID) -> DisputeTicketResult | None: ...

    def get_latest_for_sub_order(self, sub_order_id: UUID) -> DisputeTicketResult | None: ...

    def create_ticket(
        self,
        *,
        sub_order_id: UUID,
        order_id: UUID,
        order_number: str,
        buyer_user_id: UUID,
        store_id: UUID,
        store_name: str,
        reason: str,
        evidence_url: str,
    ) -> DisputeTicketResult: ...

    def save_seller_response(
        self,
        *,
        dispute_id: UUID,
        seller_response: str,
    ) -> DisputeTicketResult: ...

    def save_admin_resolution(
        self,
        *,
        dispute_id: UUID,
        status: str,
        admin_notes: str,
        refund_amount_satang: int,
        resolved_by_user_id: UUID,
        resolved_at: datetime,
    ) -> DisputeTicketResult: ...

    def list_for_buyer(self, buyer_user_id: UUID) -> tuple[DisputeTicketResult, ...]: ...

    def list_for_store(self, store_id: UUID) -> tuple[DisputeTicketResult, ...]: ...

    def list_all_for_admin(self, status_filter: str = "") -> tuple[DisputeTicketResult, ...]: ...


class OpenDisputeUseCase:
    """Buyer reports a delivered shipment, or one that seems lost on its way."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        dispute_repo: DisputeRepositoryPort,
        payout_port: OrderPayoutPort,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._dispute_repo = dispute_repo
        self._payout_port = payout_port

    def execute(
        self,
        *,
        buyer_user_id: UUID,
        order_id: UUID,
        sub_order_id: UUID,
        reason: str,
        evidence_url: str = "",
    ) -> DisputeTicketResult:
        cleaned_reason = reason.strip()
        if len(cleaned_reason) < 5:
            raise ValidationDomainError("Dispute reason must be at least 5 characters.")

        with self._uow:
            order = self._order_repo.get_for_update(order_id)
            if order is None:
                raise OrderNotFoundError()
            order.ensure_buyer_owns(buyer_user_id)

            target_sub = order.get_sub_order(sub_order_id)
            target_sub.ensure_buyer_can_report_problem(now=datetime.now(UTC))
            earlier = self._dispute_repo.get_latest_for_sub_order(sub_order_id)
            # One decision per shipment, except that a parcel reported lost can still arrive
            # broken
            arrived_since = (
                earlier is not None
                and earlier.resolved_at is not None
                and target_sub.delivered_at is not None
                and earlier.resolved_at < target_sub.delivered_at
            )
            if earlier is not None and not arrived_since:
                raise ConflictDomainError("A dispute ticket already exists for this shipment.")
            if target_sub.fulfillment_status == FulfillmentStatus.DELIVERED:
                self._payout_port.hold_for_dispute(
                    store_id=target_sub.store_id, sub_order_id=target_sub.id
                )

            return self._dispute_repo.create_ticket(
                sub_order_id=target_sub.id,
                order_id=order.id,
                order_number=order.order_number,
                buyer_user_id=buyer_user_id,
                store_id=target_sub.store_id,
                store_name=target_sub.store_name,
                reason=cleaned_reason,
                evidence_url=evidence_url.strip()[:500],
            )


class SellerRespondDisputeUseCase:
    """Seller submits their response to an open buyer dispute for their own store."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        dispute_repo: DisputeRepositoryPort,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._uow = uow
        self._dispute_repo = dispute_repo
        self._vendor_port = vendor_port

    def execute(
        self,
        *,
        actor_user_id: UUID,
        dispute_id: UUID,
        seller_response: str,
    ) -> DisputeTicketResult:
        cleaned = seller_response.strip()
        if len(cleaned) < 5:
            raise ValidationDomainError("Seller response must be at least 5 characters.")
        store_id = self._vendor_port.require_store_id_for_orders(actor_user_id)

        with self._uow:
            ticket = self._dispute_repo.get_by_id_for_update(dispute_id)
            if ticket is None:
                raise NotFoundDomainError("Dispute ticket not found.")
            if ticket.store_id != store_id:
                raise PermissionDeniedDomainError("You cannot respond to another store's dispute.")
            if ticket.status != "open":
                raise ConflictDomainError(
                    f"Cannot respond to dispute in status '{ticket.status}'."
                )
            return self._dispute_repo.save_seller_response(
                dispute_id=ticket.id,
                seller_response=cleaned,
            )


class AdminResolveDisputeUseCase:
    """Platform Admin resolves a dispute: approve refund (+ restock + payout clawback) or reject."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        dispute_repo: DisputeRepositoryPort,
        inventory_port: OrderInventoryPort,
        payment_refund_port: OrderPaymentRefundPort,
        payout_port: OrderPayoutPort,
        notification_port: OrderNotificationPort | None = None,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._dispute_repo = dispute_repo
        self._inventory_port = inventory_port
        self._payment_refund_port = payment_refund_port
        self._payout_port = payout_port
        self._notification_port = notification_port

    def execute(
        self,
        *,
        admin_user_id: UUID,
        dispute_id: UUID,
        decision: str,
        admin_notes: str = "",
    ) -> DisputeTicketResult:
        if decision not in {"approve_refund", "reject"}:
            raise ValidationDomainError("decision must be 'approve_refund' or 'reject'.")

        with self._uow:
            ticket = self._dispute_repo.get_by_id_for_update(dispute_id)
            if ticket is None:
                raise NotFoundDomainError("Dispute ticket not found.")
            if ticket.status not in OPEN_DISPUTE_STATUSES:
                raise ConflictDomainError("Dispute ticket has already been resolved.")

            # Also when rejecting, so the seller cannot mark it delivered at the same moment
            order = self._order_repo.get_for_update(ticket.order_id)
            if order is None:
                raise OrderNotFoundError()
            target_sub = order.get_sub_order(ticket.sub_order_id)
            refund_satang = 0
            final_status = "rejected"
            if decision == "approve_refund":
                final_status = "approved_refund"
                refund_satang = target_sub.paid_satang
                self._payment_refund_port.issue_partial_refund(
                    order_id=order.id,
                    sub_order_id=target_sub.id,
                    buyer_user_id=order.buyer_user_id,
                    amount_satang=refund_satang,
                    currency=order.currency,
                )
                # A lost parcel never came back to the shelf, and its seller was never paid
                if target_sub.fulfillment_status == FulfillmentStatus.DELIVERED:
                    sku_quantities: dict[UUID, int] = defaultdict(int)
                    for item in target_sub.items:
                        sku_quantities[item.sku_id] += item.quantity
                    self._inventory_port.restock_refund(
                        sku_quantities=dict(sku_quantities),
                        actor_user_id=admin_user_id,
                        reason=f"RMA dispute refund for {order.order_number}",
                    )
                    self._payout_port.record_refund_clawback(
                        store_id=target_sub.store_id,
                        sub_order_id=target_sub.id,
                        goods_satang=target_sub.goods_paid_satang,
                        shipping_fee_satang=target_sub.shipping_fee_satang,
                        order_number=order.order_number,
                    )
                other_subs = [s for s in order.sub_orders if s.id != target_sub.id]
                all_terminated = all(
                    s.fulfillment_status
                    in {FulfillmentStatus.CANCELLED, FulfillmentStatus.REFUNDED}
                    for s in other_subs
                )
                next_parent_status = OrderStatus.REFUNDED if all_terminated else OrderStatus.PAID
                self._order_repo.update_single_sub_order_and_parent(
                    order_id=order.id,
                    sub_order_id=target_sub.id,
                    sub_order_status=FulfillmentStatus.REFUNDED,
                    parent_order_status=next_parent_status,
                )

            self._payout_port.release_earnings(sub_order_id=target_sub.id)
            resolved = self._dispute_repo.save_admin_resolution(
                dispute_id=ticket.id,
                status=final_status,
                admin_notes=admin_notes.strip(),
                refund_amount_satang=refund_satang,
                resolved_by_user_id=admin_user_id,
                resolved_at=datetime.now(UTC),
            )
            if self._notification_port is not None:
                title = (
                    f"Refund approved for {resolved.order_number}"
                    if final_status == "approved_refund"
                    else f"Dispute update for {resolved.order_number}"
                )
                body = (
                    f"Admin approved your RMA refund ({refund_satang / 100:,.2f} THB)."
                    if final_status == "approved_refund"
                    else f"Admin resolved your dispute as rejected. {resolved.admin_notes}".strip()
                )
                self._notification_port.enqueue_notification(
                    topic="dispute.resolved",
                    recipient_user_id=resolved.buyer_user_id,
                    category="order",
                    title=title,
                    body=body,
                    action_url=f"/orders/{resolved.order_id}",
                    send_email=True,
                )
            return resolved


class ListBuyerDisputesQuery:
    """Lists all RMA dispute tickets opened by the authenticated buyer."""

    def __init__(self, *, dispute_repo: DisputeRepositoryPort) -> None:
        self._repo = dispute_repo

    def execute(self, buyer_user_id: UUID) -> tuple[DisputeTicketResult, ...]:
        return self._repo.list_for_buyer(buyer_user_id)


class ListSellerDisputesQuery:
    """Lists all RMA dispute tickets scoped to the seller's store."""

    def __init__(
        self,
        *,
        dispute_repo: DisputeRepositoryPort,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._repo = dispute_repo
        self._vendor_port = vendor_port

    def execute(self, actor_user_id: UUID) -> tuple[DisputeTicketResult, ...]:
        store_id = self._vendor_port.require_store_id_for_orders(actor_user_id)
        return self._repo.list_for_store(store_id)


class ListAdminDisputesQuery:
    """Lists platform-wide RMA dispute tickets for Admin mediation."""

    def __init__(self, *, dispute_repo: DisputeRepositoryPort) -> None:
        self._repo = dispute_repo

    def execute(self, status_filter: str = "") -> tuple[DisputeTicketResult, ...]:
        return self._repo.list_all_for_admin(status_filter=status_filter)
