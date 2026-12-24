"""Use case: Approved Seller creates a product with JSONB SKU variants & initial stock."""

from uuid import UUID

from apps.catalog.application.dto import CreateSellerProductCommand, ProductDetailResult
from apps.catalog.application.ports import CatalogInventoryPort, CatalogVendorPort
from apps.catalog.domain.exceptions import (
    CategoryNotFoundError,
    DuplicateSkuCodeError,
    ProductSlugAlreadyExistsError,
)
from apps.catalog.domain.repositories import CatalogRepository, NewSkuSpec
from apps.catalog.domain.value_objects import ProductStatus, SkuCode
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError
from shared_kernel.domain.slugs import slugify_identifier


class CreateSellerProductUseCase:
    """Atomically creates Product + JSONB SKUs and provisions initial inventory."""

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

    def execute(self, cmd: CreateSellerProductCommand) -> ProductDetailResult:
        store = self._vendor_port.require_approved_store(cmd.actor_user_id)

        cleaned_name = cmd.name.strip()
        if len(cleaned_name) < 3:
            raise ValidationDomainError("Product name must be at least 3 characters.")
        if not cmd.skus:
            raise ValidationDomainError("At least one SKU variant is required.")

        raw_slug = cmd.slug.strip() if cmd.slug and cmd.slug.strip() else cleaned_name
        slug = slugify_identifier(raw_slug, field_name="slug")

        sku_specs: list[NewSkuSpec] = []
        initial_qty_by_code: dict[str, int] = {}
        seen_codes: set[str] = set()

        for item in cmd.skus:
            code = SkuCode(item.sku_code).value
            if code in seen_codes:
                raise DuplicateSkuCodeError(code)
            seen_codes.add(code)

            if item.price_satang <= 0:
                raise ValidationDomainError(
                    f"SKU '{code}' price_satang must be greater than 0."
                )
            if item.initial_stock < 0:
                raise ValidationDomainError(
                    f"SKU '{code}' initial_stock cannot be negative."
                )

            cleaned_attrs = {
                str(k).strip(): str(v).strip()
                for k, v in item.attributes.items()
                if str(k).strip() and str(v).strip()
            }
            sku_specs.append(
                NewSkuSpec(
                    sku_code=code,
                    price_satang=item.price_satang,
                    attributes=cleaned_attrs,
                )
            )
            initial_qty_by_code[code] = item.initial_stock

        target_status = ProductStatus.ACTIVE if cmd.publish_immediately else ProductStatus.DRAFT
        stock_map: dict[UUID, int] = {}

        with self._uow:
            category = self._catalog_repo.get_category_by_id(cmd.category_id)
            if category is None or not category.is_active:
                raise CategoryNotFoundError()

            if self._catalog_repo.exists_product_slug(slug):
                raise ProductSlugAlreadyExistsError(slug)

            existing_code = self._catalog_repo.find_existing_sku_code(seen_codes)
            if existing_code is not None:
                raise DuplicateSkuCodeError(existing_code)

            product = self._catalog_repo.create_product_with_skus(
                store_id=store.store_id,
                category_id=category.id,
                name=cleaned_name,
                slug=slug,
                description=cmd.description.strip(),
                status=target_status,
                skus=tuple(sku_specs),
            )

            for created_sku in product.skus:
                qty = initial_qty_by_code[created_sku.sku_code]
                self._inventory_port.provision_initial_stock(
                    sku_id=created_sku.id,
                    store_id=store.store_id,
                    sku_code=created_sku.sku_code,
                    product_name=product.name,
                    initial_qty=qty,
                    actor_user_id=cmd.actor_user_id,
                )
                stock_map[created_sku.id] = qty

        return ProductDetailResult.from_entity(
            product,
            store_name=store.store_name,
            stock_map=stock_map,
        )
