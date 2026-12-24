"""Use case: Seller updates publication status of an owned product."""

from apps.catalog.application.dto import ProductDetailResult, UpdateProductStatusCommand
from apps.catalog.application.ports import CatalogInventoryPort, CatalogVendorPort
from apps.catalog.domain.exceptions import ProductNotFoundError
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


class UpdateProductStatusUseCase:
    """Publishes or archives a product strictly owned by the seller's store."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port

    def execute(self, cmd: UpdateProductStatusCommand) -> ProductDetailResult:
        store = self._vendor_port.require_approved_store(cmd.actor_user_id)

        with self._uow:
            product = self._catalog_repo.get_product_by_id(cmd.product_id)
            if product is None:
                raise ProductNotFoundError()
            product.ensure_owned_by(store.store_id)
            updated = self._catalog_repo.update_product_status(
                product.transition_status(cmd.status)
            )

        stock_map = self._inventory_port.get_available_map({s.id for s in updated.skus})
        return ProductDetailResult.from_entity(
            updated,
            store_name=store.store_name,
            stock_map=stock_map,
        )
