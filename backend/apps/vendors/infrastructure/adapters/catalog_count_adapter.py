"""Adapter querying active product counts from catalog via CatalogContainer."""

from uuid import UUID


class VendorCatalogCountAdapter:
    """Calls catalog public query lazily without importing catalog.infrastructure."""

    def count_active_products(self, store_id: UUID) -> int:
        from apps.catalog.container import CatalogContainer

        return CatalogContainer.count_store_active_products_query().execute(store_id)
