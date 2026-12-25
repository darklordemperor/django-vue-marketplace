"""Adapters bridging orders ports to cart, catalog, inventory, and vendors."""

from datetime import datetime
from uuid import UUID

from apps.cart.container import CartContainer
from apps.catalog.container import CatalogContainer
from apps.inventory.container import InventoryContainer
from apps.inventory.domain.repositories import StockLineRequest
from apps.orders.application.ports import OrderSkuMetadata
from apps.vendors.container import VendorsContainer
from apps.vendors.domain.value_objects import VendorStatus


class OrderCartAdapter:
    """Reads and clears buyer cart via cart application layer."""

    def lock_cart(self, user_id: UUID) -> None:
        CartContainer.lock_cart_use_case().execute(user_id)

    def get_cart_quantities(self, user_id: UUID) -> dict[UUID, int]:
        view = CartContainer.get_cart_query().execute(user_id)
        return {item.sku_id: item.quantity for item in view.items}

    def clear_cart(self, user_id: UUID) -> None:
        CartContainer.clear_cart_use_case().execute(user_id)


class OrderCatalogAdapter:
    """Reads active SKUs in approved stores via catalog application layer."""

    def get_sellable_skus(self, sku_ids: set[UUID]) -> dict[UUID, OrderSkuMetadata]:
        snapshots = CatalogContainer.get_active_checkout_skus_query().execute(sku_ids)
        return {
            sid: OrderSkuMetadata(
                sku_id=snap.sku_id,
                store_id=snap.store_id,
                store_name=snap.store_name,
                product_name=snap.product_name,
                sku_code=snap.sku_code,
                unit_price_satang=snap.unit_price_satang,
                attributes=dict(snap.attributes),
            )
            for sid, snap in snapshots.items()
        }

    def get_platform_catalog_summary(self) -> tuple[int, int]:
        counts = CatalogContainer.get_platform_catalog_counts_query().execute()
        return (counts.active_products, counts.active_categories)


class OrderInventoryAdapter:
    """Delegates stock reservation, commit, release, and refund restock to inventory."""

    def reserve_stock(
        self,
        *,
        order_id: UUID,
        sku_quantities: dict[UUID, int],
        expires_at: datetime,
        actor_user_id: UUID,
    ) -> None:
        lines = tuple(
            StockLineRequest(sku_id=sid, quantity=qty)
            for sid, qty in sku_quantities.items()
        )
        InventoryContainer.reserve_order_stock_use_case().execute(
            order_id=order_id,
            lines=lines,
            expires_at=expires_at,
            actor_user_id=actor_user_id,
        )

    def commit_stock(self, *, order_id: UUID) -> None:
        InventoryContainer.commit_order_stock_use_case().execute(order_id=order_id)

    def release_stock(
        self,
        *,
        order_id: UUID,
        actor_user_id: UUID,
        reason: str,
        sku_ids: set[UUID] | None = None,
    ) -> None:
        InventoryContainer.release_order_stock_use_case().execute(
            order_id=order_id,
            actor_user_id=actor_user_id,
            reason=reason,
            sku_ids=sku_ids,
        )

    def restock_refund(
        self,
        *,
        sku_quantities: dict[UUID, int],
        actor_user_id: UUID,
        reason: str,
    ) -> None:
        lines = tuple(
            StockLineRequest(sku_id=sid, quantity=qty)
            for sid, qty in sku_quantities.items()
        )
        InventoryContainer.restock_refunded_order_use_case().execute(
            lines=lines,
            actor_user_id=actor_user_id,
            reason=reason,
        )

    def get_store_stock_health(self, store_id: UUID) -> tuple[int, int, int, int, int]:
        summary = InventoryContainer.get_store_stock_summary_query().execute(store_id)
        return (
            summary.total_skus,
            summary.total_available_units,
            summary.total_reserved_units,
            summary.low_stock_skus_count,
            summary.out_of_stock_skus_count,
        )


class OrderVendorAdapter:
    """Answers store questions via vendors application layer."""

    def require_store_id_for_orders(self, owner_user_id: UUID) -> UUID:
        return VendorsContainer.require_vendor_for_orders_query().execute(owner_user_id).id

    def get_suspended_store_ids(self, store_ids: set[UUID]) -> set[UUID]:
        stores = VendorsContainer.get_vendor_map_by_ids_query().execute(store_ids)
        return {sid for sid, store in stores.items() if store.status == VendorStatus.SUSPENDED}

    def quote_shipping_fees(self, goods_satang_by_store: dict[UUID, int]) -> dict[UUID, int]:
        return VendorsContainer.quote_shipping_fees_query().execute(goods_satang_by_store)

    def get_platform_vendor_summary(self) -> tuple[int, int, int, int]:
        counts = VendorsContainer.get_platform_vendor_counts_query().execute()
        return (
            counts.total_stores,
            counts.pending_stores,
            counts.approved_stores,
            counts.suspended_stores,
        )


class OrderPaymentRefundAdapter:
    """Delegates idempotent partial sub-order refunds to PaymentsContainer lazily."""

    def issue_partial_refund(
        self,
        *,
        order_id: UUID,
        sub_order_id: UUID,
        buyer_user_id: UUID,
        amount_satang: int,
        currency: str,
    ) -> None:
        from apps.payments.container import PaymentsContainer

        PaymentsContainer.issue_sub_order_partial_refund_use_case().execute(
            order_id=order_id,
            sub_order_id=sub_order_id,
            buyer_user_id=buyer_user_id,
            amount_satang=amount_satang,
            currency=currency,
        )


class OrderNotificationAdapter:
    """Enqueues transactional outbox notifications via NotificationsContainer lazily."""

    def enqueue_notification(
        self,
        *,
        topic: str,
        recipient_user_id: UUID,
        category: str,
        title: str,
        body: str,
        action_url: str = "",
        send_email: bool = False,
    ) -> None:
        from apps.notifications.container import NotificationsContainer

        NotificationsContainer.enqueue_outbox_notification_use_case().execute(
            topic=topic,
            recipient_user_id=recipient_user_id,
            category=category,
            title=title,
            body=body,
            action_url=action_url,
            send_email=send_email,
        )


class OrderPayoutAdapter:
    """Bridges delivered sales and RMA refund clawbacks to PayoutsContainer lazily."""

    def record_delivered_sale(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        goods_satang: int,
        shipping_fee_satang: int,
        order_number: str,
        release_at: datetime,
    ) -> None:
        from apps.payouts.container import PayoutsContainer

        PayoutsContainer.record_delivered_sale_use_case().execute(
            store_id=store_id,
            sub_order_id=sub_order_id,
            goods_satang=goods_satang,
            shipping_fee_satang=shipping_fee_satang,
            order_number=order_number,
            release_at=release_at,
        )

    def hold_for_dispute(self, *, store_id: UUID, sub_order_id: UUID) -> None:
        from apps.payouts.container import PayoutsContainer

        PayoutsContainer.earnings_hold_use_case().hold_for_dispute(
            store_id=store_id, sub_order_id=sub_order_id
        )

    def release_earnings(self, *, sub_order_id: UUID) -> None:
        from apps.payouts.container import PayoutsContainer

        PayoutsContainer.earnings_hold_use_case().release(sub_order_id=sub_order_id)

    def record_refund_clawback(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        goods_satang: int,
        shipping_fee_satang: int,
        order_number: str,
    ) -> None:
        from apps.payouts.container import PayoutsContainer

        PayoutsContainer.record_refund_clawback_use_case().execute(
            store_id=store_id,
            sub_order_id=sub_order_id,
            goods_satang=goods_satang,
            shipping_fee_satang=shipping_fee_satang,
            order_number=order_number,
        )


class OrderFlashSaleAdapter:
    """Bridges checkout SKU quota checks to CatalogContainer lazily."""

    def claim_flash_sale_quota(self, *, sku_id: UUID, quantity: int) -> UUID | None:
        return CatalogContainer.claim_flash_sale_quota_use_case().execute(
            sku_id=sku_id,
            quantity=quantity,
        )

    def release_flash_sale_quota(self, *, flash_item_id: UUID, quantity: int) -> None:
        CatalogContainer.release_flash_sale_quota_use_case().execute(
            flash_item_id=flash_item_id,
            quantity=quantity,
        )
