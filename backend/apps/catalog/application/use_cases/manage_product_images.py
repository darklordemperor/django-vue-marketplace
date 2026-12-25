"""Use cases for seller product image uploads and removals."""

from apps.catalog.application.dto import (
    DeleteProductImageCommand,
    ProductImageResult,
    UploadProductImageCommand,
)
from apps.catalog.application.ports import CatalogVendorPort, MediaStoragePort
from apps.catalog.domain.exceptions import ProductNotFoundError
from apps.catalog.domain.repositories import CatalogRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError

MAX_IMAGES_PER_PRODUCT = 8


class UploadProductImageUseCase:
    """Validates ownership, stores image via MediaStoragePort, and persists metadata."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        media_storage: MediaStoragePort,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._media_storage = media_storage

    def execute(self, cmd: UploadProductImageCommand) -> ProductImageResult:
        store = self._vendor_port.require_approved_store(cmd.actor_user_id)
        product = self._catalog_repo.get_product_by_id(cmd.product_id)
        if product is None:
            raise ProductNotFoundError()
        product.ensure_owned_by(store.store_id)

        if len(product.images) >= MAX_IMAGES_PER_PRODUCT:
            raise ValidationDomainError(
                f"A product can have at most {MAX_IMAGES_PER_PRODUCT} gallery images."
            )

        stored = self._media_storage.save_product_image(
            product_id=product.id,
            filename=cmd.filename,
            raw_bytes=cmd.raw_bytes,
            declared_content_type=cmd.declared_content_type,
        )
        is_primary = cmd.is_primary or len(product.images) == 0
        sort_order = len(product.images)
        alt_text = cmd.alt_text.strip()[:200] or product.name[:200]

        thumbnail_path = ""
        try:
            if cmd.thumbnail_bytes is not None:
                thumbnail_path = self._media_storage.save_product_thumbnail(
                    product_id=product.id, raw_bytes=cmd.thumbnail_bytes
                )
            with self._uow:
                created = self._catalog_repo.add_product_image(
                    product_id=product.id,
                    file_path=stored.file_path,
                    alt_text=alt_text,
                    sort_order=sort_order,
                    is_primary=is_primary,
                    content_type=stored.content_type,
                    byte_size=stored.byte_size,
                    thumbnail_path=thumbnail_path,
                )
        except Exception:
            self._media_storage.delete_file(stored.file_path)
            self._media_storage.delete_file(thumbnail_path)
            raise

        return ProductImageResult.from_entity(
            created,
            url=self._media_storage.build_public_url(created.file_path),
            thumbnail_url=self._media_storage.build_public_url(created.list_path),
        )


class DeleteProductImageUseCase:
    """Removes a gallery image from an owned product and cleans up stored bytes."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        catalog_repo: CatalogRepository,
        vendor_port: CatalogVendorPort,
        media_storage: MediaStoragePort,
    ) -> None:
        self._uow = uow
        self._catalog_repo = catalog_repo
        self._vendor_port = vendor_port
        self._media_storage = media_storage

    def execute(self, cmd: DeleteProductImageCommand) -> None:
        store = self._vendor_port.require_approved_store(cmd.actor_user_id)
        product = self._catalog_repo.get_product_by_id(cmd.product_id)
        if product is None:
            raise ProductNotFoundError()
        product.ensure_owned_by(store.store_id)

        with self._uow:
            deleted = self._catalog_repo.delete_product_image(
                product_id=product.id,
                image_id=cmd.image_id,
            )

        if deleted is None:
            raise ProductNotFoundError()
        self._media_storage.delete_file(deleted.file_path)
        self._media_storage.delete_file(deleted.thumbnail_path)
