"""Use cases & queries for overdue reservation expiry and Seller/Admin analytics."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from apps.orders.application.dto import (
    ExpiredOrdersSweepResult,
    PlatformAdminAnalyticsResult,
    SellerAnalyticsResult,
)
from apps.orders.application.ports import (
    OrderCatalogPort,
    OrderInventoryPort,
    OrderVendorPort,
)
from apps.orders.application.promotion_release import PromotionReleaser
from apps.orders.domain.repositories import OrderRepository
from apps.orders.domain.value_objects import FulfillmentStatus, OrderStatus
from shared_kernel.application.unit_of_work import AbstractUnitOfWork

SYSTEM_EXPIRY_ACTOR_ID = UUID("00000000-0000-7000-8000-000000000000")


class ExpireOverdueUnpaidOrdersUseCase:
    """Sweeps expired PENDING_PAYMENT orders, releasing reserved SKU stock safely."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], AbstractUnitOfWork],
        order_repo: OrderRepository,
        inventory_port: OrderInventoryPort,
        promotions: PromotionReleaser,
    ) -> None:
        self._uow_factory = uow_factory
        self._order_repo = order_repo
        self._inventory_port = inventory_port
        self._promotions = promotions

    def execute(
        self,
        *,
        reference_time: datetime | None = None,
        batch_limit: int = 100,
    ) -> ExpiredOrdersSweepResult:
        now = reference_time or datetime.now(UTC)
        candidate_ids = self._order_repo.list_expired_unpaid_order_ids(
            reference_time=now,
            limit=batch_limit,
        )
        expired_numbers: list[str] = []

        for order_id in candidate_ids:
            with self._uow_factory():
                locked_order = self._order_repo.get_for_update(order_id)
                if locked_order is None:
                    continue
                # Re-verify under row lock in case payment settled concurrently
                if (
                    locked_order.status != OrderStatus.PENDING_PAYMENT
                    or locked_order.reservation_expires_at > now
                ):
                    continue

                self._inventory_port.release_stock(
                    order_id=locked_order.id,
                    actor_user_id=SYSTEM_EXPIRY_ACTOR_ID,
                    reason=(
                        f"Auto-released expired reservation for {locked_order.order_number}"
                    ),
                )
                self._promotions.release_unpaid(locked_order, locked_order.open_sub_orders)
                self._order_repo.update_order_and_open_sub_statuses(
                    order_id=locked_order.id,
                    order_status=OrderStatus.CANCELLED,
                    sub_order_status=FulfillmentStatus.CANCELLED,
                )
                expired_numbers.append(locked_order.order_number)

        return ExpiredOrdersSweepResult(
            expired_count=len(expired_numbers),
            expired_order_numbers=tuple(expired_numbers),
        )


class GetSellerDashboardAnalyticsQuery:
    """Composes single-query SellerSubOrder & Inventory stock aggregations."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
        inventory_port: OrderInventoryPort,
    ) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port

    def execute(self, actor_user_id: UUID) -> SellerAnalyticsResult:
        store_id = self._vendor_port.require_store_id_for_orders(actor_user_id)
        order_metrics = self._order_repo.get_seller_sub_order_metrics(store_id)
        (
            total_skus,
            avail_units,
            reserved_units,
            low_stock,
            out_of_stock,
        ) = self._inventory_port.get_store_stock_health(store_id)

        return SellerAnalyticsResult(
            gross_paid_revenue_satang=order_metrics.gross_paid_revenue_satang,
            total_sub_orders=order_metrics.total_sub_orders,
            awaiting_fulfillment_count=order_metrics.awaiting_fulfillment_count,
            shipped_count=order_metrics.shipped_count,
            delivered_count=order_metrics.delivered_count,
            cancelled_or_refunded_count=order_metrics.cancelled_or_refunded_count,
            total_skus=total_skus,
            total_available_units=avail_units,
            total_reserved_units=reserved_units,
            low_stock_skus_count=low_stock,
            out_of_stock_skus_count=out_of_stock,
        )


class GetPlatformAdminAnalyticsQuery:
    """Composes single-query platform GMV, order, vendor, and catalog aggregations."""

    def __init__(
        self,
        *,
        order_repo: OrderRepository,
        vendor_port: OrderVendorPort,
        catalog_port: OrderCatalogPort,
    ) -> None:
        self._order_repo = order_repo
        self._vendor_port = vendor_port
        self._catalog_port = catalog_port

    def execute(
        self,
        *,
        reference_time: datetime | None = None,
    ) -> PlatformAdminAnalyticsResult:
        now = reference_time or datetime.now(UTC)
        order_metrics = self._order_repo.get_platform_order_metrics(reference_time=now)
        (
            total_stores,
            pending_stores,
            approved_stores,
            suspended_stores,
        ) = self._vendor_port.get_platform_vendor_summary()
        active_prods, active_cats = self._catalog_port.get_platform_catalog_summary()

        return PlatformAdminAnalyticsResult(
            paid_gmv_satang=order_metrics.paid_gmv_satang,
            total_orders_count=order_metrics.total_orders_count,
            paid_orders_count=order_metrics.paid_orders_count,
            pending_payment_orders_count=order_metrics.pending_payment_orders_count,
            overdue_unpaid_orders_count=order_metrics.overdue_unpaid_orders_count,
            cancelled_orders_count=order_metrics.cancelled_orders_count,
            refunded_orders_count=order_metrics.refunded_orders_count,
            total_stores=total_stores,
            pending_stores_count=pending_stores,
            approved_stores_count=approved_stores,
            suspended_stores_count=suspended_stores,
            active_products_count=active_prods,
            active_categories_count=active_cats,
        )
