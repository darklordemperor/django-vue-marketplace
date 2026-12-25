"""Order lifecycle transitions, seller fulfillment, and buyer/seller queries."""

from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from apps.orders.application.dto import (
    AdvanceFulfillmentCommand,
    OrderDetailResult,
    SellerSubOrderResult,
)
from apps.orders.application.ports import (
    OrderInventoryPort,
    OrderNotificationPort,
    OrderPaymentRefundPort,
    OrderPayoutPort,
    OrderVendorPort,
)
from apps.orders.application.promotion_release import PromotionReleaser
from apps.orders.application.use_cases.disputes import OPEN_DISPUTE_STATUSES, DisputeRepositoryPort
from apps.orders.domain.entities import Order, SellerSubOrder
from apps.orders.domain.exceptions import (
    InvalidOrderStateTransitionError,
    OrderNotFoundError,
    SubOrderNotFoundError,
)
from apps.orders.domain.repositories import OrderRepository
from apps.orders.domain.value_objects import RETURN_WINDOW, FulfillmentStatus, OrderStatus
from shared_kernel.application.pagination import PagedResult, PageParams
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ConflictDomainError


def _to_buyer_results(
    orders: tuple[Order, ...], vendor_port: OrderVendorPort
) -> tuple[OrderDetailResult, ...]:
    """Adds which stores are suspended: their buyers may cancel more."""
    suspended = vendor_port.get_suspended_store_ids(
        {sub.store_id for order in orders for sub in order.sub_orders}
    )
    return tuple(OrderDetailResult.from_entity(o, suspended_store_ids=suspended) for o in orders)


class CancelUnpaidOrderUseCase:
    """Buyer cancels an unpaid order, releasing stock, quota, and coupon use atomically."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        inventory_port: OrderInventoryPort,
        promotions: PromotionReleaser,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._inventory_port = inventory_port
        self._promotions = promotions

    def execute(self, *, buyer_user_id: UUID, order_id: UUID) -> OrderDetailResult:
        with self._uow:
            order = self._order_repo.get_for_update(order_id)
            if order is None:
                raise OrderNotFoundError()
            order.ensure_buyer_owns(buyer_user_id)
            order.ensure_can_cancel()

            self._inventory_port.release_stock(
                order_id=order.id,
                actor_user_id=buyer_user_id,
                reason=f"Buyer cancelled unpaid order {order.order_number}",
            )
            self._promotions.release_unpaid(order, order.open_sub_orders)
            updated = self._order_repo.update_order_and_open_sub_statuses(
                order_id=order.id,
                order_status=OrderStatus.CANCELLED,
                sub_order_status=FulfillmentStatus.CANCELLED,
            )

        return OrderDetailResult.from_entity(updated)


class MarkOrderPaidUseCase:
    """Commits reserved stock and transitions Order -> PAID, SubOrders -> PROCESSING."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        inventory_port: OrderInventoryPort,
        notification_port: OrderNotificationPort | None = None,
    ) -> None:
        self._order_repo = order_repo
        self._inventory_port = inventory_port
        self._notification_port = notification_port

    def execute(self, *, order_id: UUID) -> OrderDetailResult:
        order = self._order_repo.get_for_update(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.ensure_can_mark_paid()

        self._inventory_port.commit_stock(order_id=order.id)
        updated = self._order_repo.update_order_and_open_sub_statuses(
            order_id=order.id,
            order_status=OrderStatus.PAID,
            sub_order_status=FulfillmentStatus.PROCESSING,
        )
        if self._notification_port is not None:
            self._notification_port.enqueue_notification(
                topic="order.paid",
                recipient_user_id=updated.buyer_user_id,
                category="order",
                title=f"Payment confirmed for {updated.order_number}",
                body="Your order is paid and sellers have started preparing your shipments.",
                action_url=f"/orders/{updated.id}",
                send_email=True,
            )
        return OrderDetailResult.from_entity(updated)


class RefundPaidOrderUseCase:
    """Restocks order items and transitions Order & SubOrders -> REFUNDED."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        inventory_port: OrderInventoryPort,
        promotions: PromotionReleaser,
    ) -> None:
        self._order_repo = order_repo
        self._inventory_port = inventory_port
        self._promotions = promotions

    def execute(self, *, order_id: UUID, actor_user_id: UUID) -> OrderDetailResult:
        order = self._order_repo.get_for_update(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.ensure_can_refund()

        sku_totals: dict[UUID, int] = defaultdict(int)
        for sub in order.open_sub_orders:
            for item in sub.items:
                sku_totals[item.sku_id] += item.quantity

        self._inventory_port.restock_refund(
            sku_quantities=dict(sku_totals),
            actor_user_id=actor_user_id,
            reason=f"Refunded order {order.order_number}",
        )
        self._promotions.release_flash_quota(order.open_sub_orders)
        updated = self._order_repo.update_order_and_open_sub_statuses(
            order_id=order.id,
            order_status=OrderStatus.REFUNDED,
            sub_order_status=FulfillmentStatus.REFUNDED,
        )
        return OrderDetailResult.from_entity(updated)


def _credit_seller(
    payout_port: OrderPayoutPort, sub: SellerSubOrder, *, release_at: datetime
) -> None:
    payout_port.record_delivered_sale(
        store_id=sub.store_id,
        sub_order_id=sub.id,
        goods_satang=sub.goods_paid_satang,
        shipping_fee_satang=sub.shipping_fee_satang,
        order_number=sub.order_number,
        release_at=release_at,
    )


class ConfirmReceiptUseCase:
    """Buyer says a shipment arrived and is fine, so the seller need not wait for the money."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
        payout_port: OrderPayoutPort,
        dispute_repo: DisputeRepositoryPort,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._vendor_port = vendor_port
        self._payout_port = payout_port
        self._dispute_repo = dispute_repo

    def execute(
        self, *, buyer_user_id: UUID, order_id: UUID, sub_order_id: UUID
    ) -> OrderDetailResult:
        now = datetime.now(UTC)
        with self._uow:
            order = self._order_repo.get_for_update(order_id)
            if order is None:
                raise OrderNotFoundError()
            order.ensure_buyer_owns(buyer_user_id)
            received = order.get_sub_order(sub_order_id).confirm_receipt(now=now)

            ticket = self._dispute_repo.get_latest_for_sub_order(sub_order_id)
            if ticket is not None and ticket.status in OPEN_DISPUTE_STATUSES:
                raise ConflictDomainError(
                    "You reported a problem with this shipment. Wait for the decision first."
                )
            saved = self._order_repo.save_sub_order_fulfillment(received)
            # Does nothing when the seller already marked it delivered
            _credit_seller(self._payout_port, saved, release_at=now)
            self._payout_port.release_earnings(sub_order_id=saved.id)
            updated = self._order_repo.get_by_id(order_id)

        if updated is None:
            raise OrderNotFoundError()
        return _to_buyer_results((updated,), self._vendor_port)[0]


class AdvanceSubOrderFulfillmentUseCase:
    """Seller transitions an owned SellerSubOrder (PACKED -> SHIPPED -> DELIVERED)."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
        payout_port: OrderPayoutPort,
        dispute_repo: DisputeRepositoryPort,
        notification_port: OrderNotificationPort | None = None,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._vendor_port = vendor_port
        self._payout_port = payout_port
        self._dispute_repo = dispute_repo
        self._notification_port = notification_port

    def execute(self, cmd: AdvanceFulfillmentCommand) -> SellerSubOrderResult:
        store_id = self._vendor_port.require_store_id_for_orders(cmd.actor_user_id)
        now = datetime.now(UTC)

        with self._uow:
            sub = self._order_repo.get_sub_order_for_update(cmd.sub_order_id)
            if sub is None:
                raise SubOrderNotFoundError()
            sub.ensure_owned_by(store_id)
            transitioned = sub.advance_fulfillment(
                target_status=cmd.target_status,
                now=now,
                tracking_number=cmd.tracking_number,
            )
            saved = self._order_repo.save_sub_order_fulfillment(transitioned)
            if saved.fulfillment_status == FulfillmentStatus.DELIVERED:
                _credit_seller(self._payout_port, saved, release_at=now + RETURN_WINDOW)
                # Reported as lost, then marked delivered: the money waits for the decision
                ticket = self._dispute_repo.get_latest_for_sub_order(saved.id)
                if ticket is not None and ticket.status in OPEN_DISPUTE_STATUSES:
                    self._payout_port.hold_for_dispute(
                        store_id=saved.store_id, sub_order_id=saved.id
                    )
            if self._notification_port is not None:
                status_label = saved.fulfillment_status.value
                self._notification_port.enqueue_notification(
                    topic="sub_order.fulfillment_updated",
                    recipient_user_id=saved.buyer_user_id,
                    category="shipment",
                    title=f"{saved.store_name}: {saved.order_number} is {status_label}",
                    body=(
                        f"Tracking: {saved.tracking_number}"
                        if saved.tracking_number
                        else f"Shipment from {saved.store_name} moved to {status_label}."
                    ),
                    action_url=f"/orders/{saved.order_id}",
                    send_email=saved.fulfillment_status == FulfillmentStatus.SHIPPED,
                )

        return SellerSubOrderResult.from_entity(saved)


class ListBuyerOrdersQuery:
    """Pages through the authenticated buyer's orders, newest first."""

    def __init__(self, *, order_repo: OrderRepository, vendor_port: OrderVendorPort) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port

    def execute(
        self,
        buyer_user_id: UUID,
        *,
        page_params: PageParams,
    ) -> PagedResult[OrderDetailResult]:
        norm = page_params.normalized()
        orders, total = self._order_repo.page_for_buyer(
            buyer_user_id,
            offset=norm.offset,
            limit=norm.page_size,
        )
        return PagedResult(
            items=_to_buyer_results(orders, self._vendor_port),
            total_count=total,
            page=norm.page,
            page_size=norm.page_size,
        )


class GetBuyerOrderDetailQuery:
    """Fetches a single order strictly owned by the authenticated buyer."""

    def __init__(self, *, order_repo: OrderRepository, vendor_port: OrderVendorPort) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port

    def execute(self, *, buyer_user_id: UUID, order_id: UUID) -> OrderDetailResult:
        order = self._order_repo.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError()
        order.ensure_buyer_owns(buyer_user_id)
        return _to_buyer_results((order,), self._vendor_port)[0]


class GetOrderForPaymentQuery:
    """Cross-module read query verifying buyer ownership and returning order totals."""

    def __init__(self, *, order_repo: OrderRepository) -> None:
        self._order_repo = order_repo

    def execute(
        self,
        *,
        order_id: UUID,
        buyer_user_id: UUID | None = None,
        for_update: bool = False,
    ) -> OrderDetailResult:
        order = (
            self._order_repo.get_for_update(order_id)
            if for_update
            else self._order_repo.get_by_id(order_id)
        )
        if order is None:
            raise OrderNotFoundError()
        if buyer_user_id is not None:
            order.ensure_buyer_owns(buyer_user_id)
        return OrderDetailResult.from_entity(order)


class PageSellerSubOrdersQuery:
    """Pages through SellerSubOrders of the caller's vendor store, newest first."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port

    def execute(
        self,
        actor_user_id: UUID,
        *,
        page_params: PageParams,
    ) -> PagedResult[SellerSubOrderResult]:
        store_id = self._vendor_port.require_store_id_for_orders(actor_user_id)
        norm = page_params.normalized()
        subs, total = self._order_repo.page_sub_orders_for_store(
            store_id,
            offset=norm.offset,
            limit=norm.page_size,
        )
        return PagedResult(
            items=tuple(SellerSubOrderResult.from_entity(s) for s in subs),
            total_count=total,
            page=norm.page,
            page_size=norm.page_size,
        )


class ListSellerSubOrdersQuery:
    """Lists every SellerSubOrder of the caller's store. Only for the full CSV export."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port

    def execute(self, actor_user_id: UUID) -> tuple[SellerSubOrderResult, ...]:
        store_id = self._vendor_port.require_store_id_for_orders(actor_user_id)
        subs = self._order_repo.list_sub_orders_for_store(store_id)
        return tuple(SellerSubOrderResult.from_entity(s) for s in subs)


class CancelBuyerSubOrderUseCase:
    """Cancels a single SellerSubOrder (unpaid stock release OR paid restock + partial refund)."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        inventory_port: OrderInventoryPort,
        payment_refund_port: OrderPaymentRefundPort,
        promotions: PromotionReleaser,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._uow = uow
        self._vendor_port = vendor_port
        self._order_repo = order_repo
        self._inventory_port = inventory_port
        self._payment_refund_port = payment_refund_port
        self._promotions = promotions

    def execute(
        self,
        *,
        buyer_user_id: UUID,
        order_id: UUID,
        sub_order_id: UUID,
    ) -> OrderDetailResult:
        with self._uow:
            order = self._order_repo.get_for_update(order_id)
            if order is None:
                raise OrderNotFoundError()
            order.ensure_buyer_owns(buyer_user_id)

            target_sub = order.get_sub_order(sub_order_id)
            suspended = self._vendor_port.get_suspended_store_ids({target_sub.store_id})
            if not target_sub.can_buyer_cancel(
                now=datetime.now(UTC), store_suspended=bool(suspended)
            ):
                raise InvalidOrderStateTransitionError(
                    f"Cannot cancel shipment in status '{target_sub.fulfillment_status.value}'."
                )

            other_subs = [s for s in order.sub_orders if s.id != sub_order_id]

            if target_sub.fulfillment_status == FulfillmentStatus.AWAITING_PAYMENT:
                sku_ids = {item.sku_id for item in target_sub.items}
                self._inventory_port.release_stock(
                    order_id=order.id,
                    actor_user_id=buyer_user_id,
                    reason=(
                        f"Buyer cancelled store split {target_sub.store_name} "
                        f"in {order.order_number}"
                    ),
                    sku_ids=sku_ids,
                )
                self._promotions.release_unpaid(order, (target_sub,))
                all_cancelled = all(
                    s.fulfillment_status == FulfillmentStatus.CANCELLED for s in other_subs
                )
                next_parent_status = (
                    OrderStatus.CANCELLED if all_cancelled else OrderStatus.PENDING_PAYMENT
                )
                remaining_total = sum(
                    s.paid_satang
                    for s in other_subs
                    if s.fulfillment_status != FulfillmentStatus.CANCELLED
                )
                updated = self._order_repo.update_single_sub_order_and_parent(
                    order_id=order.id,
                    sub_order_id=target_sub.id,
                    sub_order_status=FulfillmentStatus.CANCELLED,
                    parent_order_status=next_parent_status,
                    new_parent_total_satang=remaining_total if remaining_total > 0 else None,
                )
            else:
                # Paid but not shipped: restock + idempotent partial refund
                sku_quantities: dict[UUID, int] = defaultdict(int)
                for item in target_sub.items:
                    sku_quantities[item.sku_id] += item.quantity
                self._inventory_port.restock_refund(
                    sku_quantities=dict(sku_quantities),
                    actor_user_id=buyer_user_id,
                    reason=(
                        f"Buyer partial cancel/refund {target_sub.store_name} "
                        f"in {order.order_number}"
                    ),
                )
                self._promotions.release_flash_quota((target_sub,))
                self._payment_refund_port.issue_partial_refund(
                    order_id=order.id,
                    sub_order_id=target_sub.id,
                    buyer_user_id=buyer_user_id,
                    amount_satang=target_sub.paid_satang,
                    currency=order.currency,
                )
                all_terminated = all(
                    s.fulfillment_status
                    in {FulfillmentStatus.CANCELLED, FulfillmentStatus.REFUNDED}
                    for s in other_subs
                )
                next_parent_status = OrderStatus.REFUNDED if all_terminated else OrderStatus.PAID
                updated = self._order_repo.update_single_sub_order_and_parent(
                    order_id=order.id,
                    sub_order_id=target_sub.id,
                    sub_order_status=FulfillmentStatus.REFUNDED,
                    parent_order_status=next_parent_status,
                )

        return _to_buyer_results((updated,), self._vendor_port)[0]


class FindDeliveredSubOrderForSkusQuery:
    """Cross-module query checking whether a buyer has a DELIVERED sub-order for given SKUs."""

    def __init__(self, *, order_repo: OrderRepository) -> None:
        self._order_repo = order_repo

    def execute(self, *, buyer_user_id: UUID, sku_ids: set[UUID]) -> UUID | None:
        return self._order_repo.find_delivered_sub_order_for_skus(
            buyer_user_id=buyer_user_id,
            sku_ids=sku_ids,
        )
