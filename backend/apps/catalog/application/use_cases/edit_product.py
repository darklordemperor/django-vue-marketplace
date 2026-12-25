"""Use case: Seller edits name, description, category, and prices of an owned product."""

from datetime import UTC, datetime

from apps.catalog.application.dto import EditProductCommand, ProductDetailResult
from apps.catalog.application.ports import CatalogInventoryPort, CatalogVendorPort
from apps.catalog.application.use_cases.csv_and_flash_sales import FlashSaleRepositoryPort
from apps.catalog.domain.entities import Product
from apps.catalog.domain.exceptions import (
    CategoryNotFoundError,
    PriceBelowFlashSaleError,
    ProductChangedError,
    ProductNotFoundError,
)
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class EditProductUseCase:
    """Saves an edit only if nobody else changed the product since the seller opened it.

    The slug stays, so links to the product keep working. Orders keep their own copy of the
    name and price.
    """

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        flash_repo: FlashSaleRepositoryPort,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._flash_repo = flash_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port

    def execute(self, cmd: EditProductCommand) -> ProductDetailResult:
        store = self._vendor_port.require_approved_store(cmd.actor_user_id)

        with self._uow:
            product = self._catalog_repo.get_product_by_id(cmd.product_id)
            if product is None:
                raise ProductNotFoundError()
            product.ensure_owned_by(store.store_id)

            name = product.name if cmd.name is None else cmd.name.strip()
            if len(name) < 3:
                raise ValidationDomainError("Product name must be at least 3 characters.")
            if cmd.category_id is not None and cmd.category_id != product.category_id:
                category = self._catalog_repo.get_category_by_id(cmd.category_id)
                if category is None or not category.is_active:
                    raise CategoryNotFoundError()
            sku_prices = dict(cmd.sku_prices)
            self._check_prices(product, cmd)

            updated = self._catalog_repo.update_product_details(
                product_id=product.id,
                expected_version=cmd.expected_version,
                name=name,
                description=(
                    product.description if cmd.description is None else cmd.description.strip()
                ),
                category_id=cmd.category_id or product.category_id,
                sku_prices=sku_prices,
            )
            if updated is None:
                raise ProductChangedError()

            # After the save: the changed SKU rows are locked now, so no new sale can slip in
            sale_prices = self._flash_repo.get_highest_sale_price_map(
                sku_ids=set(sku_prices), now=datetime.now(UTC)
            )
            for sku in updated.skus:
                sale_price = sale_prices.get(sku.id)
                if sale_price is not None and sku.price_satang <= sale_price:
                    raise PriceBelowFlashSaleError(sku.sku_code, sale_price)

            sku_ids = {sku.id for sku in updated.skus}
            if updated.name != product.name:
                self._inventory_port.rename_product(sku_ids, updated.name)

        return ProductDetailResult.from_entity(
            updated,
            store_name=store.store_name,
            stock_map=self._inventory_port.get_available_map(sku_ids),
        )

    @staticmethod
    def _check_prices(product: Product, cmd: EditProductCommand) -> None:
        sku_codes = {sku.id: sku.sku_code for sku in product.skus}
        seen = set()
        for sku_id, price_satang in cmd.sku_prices:
            if sku_id not in sku_codes or sku_id in seen:
                raise ValidationDomainError("Each variant must belong to this product, once.")
            seen.add(sku_id)
            if price_satang <= 0:
                raise ValidationDomainError(
                    f"SKU '{sku_codes[sku_id]}' price_satang must be greater than 0."
                )
