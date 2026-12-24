"""Adapter dispatching back-in-stock outbox notifications for restocked SKUs."""

from uuid import UUID


class StockRestockAlertAdapter:
    """Bridges inventory restocks to catalog wishlist subscribers and notifications outbox."""

    def notify_back_in_stock(
        self,
        *,
        sku_id: UUID,
        sku_code: str,
        product_name: str,
    ) -> None:
        from apps.catalog.container import CatalogContainer
        from apps.notifications.container import NotificationsContainer

        slug, user_ids = CatalogContainer.pop_back_in_stock_subscribers_use_case().execute(sku_id)
        if not user_ids:
            return
        enqueue = NotificationsContainer.enqueue_outbox_notification_use_case()
        action_url = f"/products/{slug}" if slug else "/"
        for uid in user_ids:
            enqueue.execute(
                topic="inventory.back_in_stock",
                recipient_user_id=uid,
                category="wishlist",
                title=f"Back in stock: {product_name}",
                body=f"SKU {sku_code} is available again. Order before it sells out!",
                action_url=action_url,
            )
