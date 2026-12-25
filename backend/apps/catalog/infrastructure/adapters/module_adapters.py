"""Adapters bridging catalog ports to vendors and inventory application layers."""

from uuid import UUID

from apps.catalog.application.ports import ApprovedStoreSnapshot, StoreDisplayInfo
from apps.inventory.application.dto import ProvisionStockCommand
from apps.inventory.container import InventoryContainer
from apps.inventory.domain.repositories import BulkStockProvisionSpec
from apps.vendors.container import VendorsContainer


class CatalogVendorAdapter:
    """Calls vendors queries without importing vendors.infrastructure."""

    def require_approved_store(self, owner_user_id: UUID) -> ApprovedStoreSnapshot:
        store = VendorsContainer.require_approved_vendor_by_owner_query().execute(owner_user_id)
        return ApprovedStoreSnapshot(
            store_id=store.id,
            store_name=store.store_name,
            store_slug=store.slug,
        )

    def get_store_names(self, store_ids: set[UUID]) -> dict[UUID, str]:
        stores = VendorsContainer.get_vendor_map_by_ids_query().execute(store_ids)
        return {sid: info.store_name for sid, info in stores.items()}

    def get_store_display_map(self, store_ids: set[UUID]) -> dict[UUID, StoreDisplayInfo]:
        stores = VendorsContainer.get_vendor_map_by_ids_query().execute(store_ids)
        return {
            sid: StoreDisplayInfo(
                store_id=sid,
                store_name=info.store_name,
                store_slug=info.slug,
            )
            for sid, info in stores.items()
        }

    def get_approved_store_names(self, store_ids: set[UUID]) -> dict[UUID, str]:
        stores = VendorsContainer.get_vendor_map_by_ids_query().execute(store_ids)
        return {
            sid: info.store_name
            for sid, info in stores.items()
            if info.status.value == "approved"
        }

    def get_approved_store_id_by_slug(self, slug: str) -> UUID | None:
        store = VendorsContainer.find_approved_vendor_by_slug_query().execute(slug)
        return store.id if store is not None else None


class CatalogInventoryAdapter:
    """Calls inventory use cases/queries without importing inventory.infrastructure."""

    def provision_initial_stock(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
        sku_code: str,
        product_name: str,
        initial_qty: int,
        actor_user_id: UUID,
    ) -> None:
        InventoryContainer.provision_initial_stock_use_case().execute(
            ProvisionStockCommand(
                sku_id=sku_id,
                store_id=store_id,
                sku_code=sku_code,
                product_name=product_name,
                initial_qty=initial_qty,
                actor_user_id=actor_user_id,
            )
        )

    def rename_product(self, sku_ids: set[UUID], product_name: str) -> None:
        InventoryContainer.rename_stock_items_use_case().execute(sku_ids, product_name)

    def get_available_map(self, sku_ids: set[UUID]) -> dict[UUID, int]:
        return InventoryContainer.get_available_stock_map_query().execute(sku_ids)

    def bulk_provision_initial_stock(
        self,
        items: tuple[tuple[UUID, UUID, str, str, int, UUID], ...],
    ) -> int:
        specs = tuple(
            BulkStockProvisionSpec(
                sku_id=sku_id,
                store_id=store_id,
                sku_code=sku_code,
                product_name=product_name,
                initial_qty=initial_qty,
                actor_user_id=actor_user_id,
            )
            for sku_id, store_id, sku_code, product_name, initial_qty, actor_user_id in items
        )
        return InventoryContainer.bulk_provision_stock_use_case().execute(specs)
