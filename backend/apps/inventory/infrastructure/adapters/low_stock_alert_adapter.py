"""Adapter telling store owners which SKUs are running out."""

from apps.inventory.domain.entities import StockItem


class LowStockAlertAdapter:
    """Queues one in-app notification per SKU, in the caller's transaction."""

    def notify_low_stock(self, items: tuple[StockItem, ...]) -> None:
        from apps.notifications.container import NotificationsContainer
        from apps.vendors.container import VendorsContainer

        stores = VendorsContainer.get_vendor_map_by_ids_query().execute(
            {item.store_id for item in items}
        )
        enqueue = NotificationsContainer.enqueue_outbox_notification_use_case()
        for item in items:
            store = stores.get(item.store_id)
            if store is None:
                continue
            sold_out = item.available_qty == 0
            enqueue.execute(
                topic="inventory.low_stock",
                recipient_user_id=store.owner_user_id,
                category="inventory",
                title=f"{'Sold out' if sold_out else 'Low stock'}: {item.product_name}",
                body=(
                    f"SKU {item.sku_code} is sold out. Add stock to keep selling it."
                    if sold_out
                    else f"SKU {item.sku_code} has only {item.available_qty} left."
                ),
                action_url="/seller",
            )
