"""Use case: High-throughput batch seeding of products, JSONB SKUs, and initial stock."""

from dataclasses import dataclass
from uuid import UUID

from apps.catalog.application.ports import CatalogInventoryPort
from apps.catalog.domain.repositories import BulkProductSpec, CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


@dataclass(frozen=True, slots=True)
class SeededProductBatchResult:
    """Summary of bulk-created products and provisioned SKU references."""

    products_created: int
    skus_created: int
    sku_ids_by_store: dict[UUID, tuple[UUID, ...]]


class BulkSeedCatalogProductsUseCase:
    """Atomically bulk-inserts products + JSONB SKUs and provisions stock items."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        inventory_port: CatalogInventoryPort,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._inventory_port = inventory_port

    def execute(
        self,
        *,
        product_specs: tuple[BulkProductSpec, ...],
        initial_qty_by_sku_code: dict[str, int],
        owner_by_store_id: dict[UUID, UUID],
    ) -> SeededProductBatchResult:
        with self._uow:
            prod_count, created_refs = self._catalog_repo.bulk_create_products_with_skus(
                product_specs
            )
            stock_tuples = tuple(
                (
                    ref.sku_id,
                    ref.store_id,
                    ref.sku_code,
                    ref.product_name,
                    initial_qty_by_sku_code[ref.sku_code],
                    owner_by_store_id[ref.store_id],
                )
                for ref in created_refs
            )
            self._inventory_port.bulk_provision_initial_stock(stock_tuples)

        by_store: dict[UUID, list[UUID]] = {}
        for ref in created_refs:
            by_store.setdefault(ref.store_id, []).append(ref.sku_id)

        return SeededProductBatchResult(
            products_created=prod_count,
            skus_created=len(created_refs),
            sku_ids_by_store={sid: tuple(ids) for sid, ids in by_store.items()},
        )
