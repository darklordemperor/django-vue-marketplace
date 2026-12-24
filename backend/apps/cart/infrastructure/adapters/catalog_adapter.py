"""Adapter bridging CartCatalogPort to catalog's GetActiveCheckoutSkusQuery."""

from uuid import UUID

from apps.cart.application.ports import CartSkuSnapshot
from apps.catalog.container import CatalogContainer


class CartCatalogAdapter:
    """Fetches active SKUs and live stock without importing catalog ORM models."""

    def get_sellable_skus(self, sku_ids: set[UUID]) -> dict[UUID, CartSkuSnapshot]:
        snapshots = CatalogContainer.get_active_checkout_skus_query().execute(sku_ids)
        return {
            sid: CartSkuSnapshot(
                sku_id=snap.sku_id,
                product_id=snap.product_id,
                store_id=snap.store_id,
                store_name=snap.store_name,
                product_name=snap.product_name,
                product_slug=snap.product_slug,
                sku_code=snap.sku_code,
                unit_price_satang=snap.unit_price_satang,
                attributes=dict(snap.attributes),
                available_qty=snap.available_qty,
            )
            for sid, snap in snapshots.items()
        }
