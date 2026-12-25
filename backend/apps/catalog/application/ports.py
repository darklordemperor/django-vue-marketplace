"""Cross-module outbound ports required by catalog use cases and queries."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ApprovedStoreSnapshot:
    """Minimal vendor snapshot returned across the vendor port."""

    store_id: UUID
    store_name: str
    store_slug: str = ""


@dataclass(frozen=True, slots=True)
class StoreDisplayInfo:
    """Lightweight public vendor name + slug projection for catalog cards."""

    store_id: UUID
    store_name: str
    store_slug: str


@dataclass(frozen=True, slots=True)
class StoredMediaFile:
    """Metadata returned after validating and persisting an uploaded media file."""

    file_path: str
    content_type: str
    byte_size: int


class MediaStoragePort(Protocol):
    """Outbound storage port for product media upload, deletion, and URL resolution."""

    def save_product_image(
        self,
        *,
        product_id: UUID,
        filename: str,
        raw_bytes: bytes,
        declared_content_type: str,
    ) -> StoredMediaFile: ...

    def save_product_thumbnail(self, *, product_id: UUID, raw_bytes: bytes) -> str:
        """Returns the path of the stored file."""
        ...

    def delete_file(self, file_path: str) -> None: ...

    def build_public_url(self, file_path: str) -> str: ...


class CatalogVendorPort(Protocol):
    """Outbound port querying vendor store ownership, slugs, and display names."""

    def require_approved_store(self, owner_user_id: UUID) -> ApprovedStoreSnapshot: ...

    def get_store_names(self, store_ids: set[UUID]) -> dict[UUID, str]: ...

    def get_store_display_map(self, store_ids: set[UUID]) -> dict[UUID, StoreDisplayInfo]: ...

    def get_approved_store_names(self, store_ids: set[UUID]) -> dict[UUID, str]: ...

    def get_approved_store_id_by_slug(self, slug: str) -> UUID | None: ...


class CatalogInventoryPort(Protocol):
    """Outbound port provisioning initial SKU stock and batch-reading availability."""

    def provision_initial_stock(
        self,
        *,
        sku_id: UUID,
        store_id: UUID,
        sku_code: str,
        product_name: str,
        initial_qty: int,
        actor_user_id: UUID,
    ) -> None: ...

    def rename_product(self, sku_ids: set[UUID], product_name: str) -> None: ...

    def get_available_map(self, sku_ids: set[UUID]) -> dict[UUID, int]: ...

    def bulk_provision_initial_stock(
        self,
        items: tuple[tuple[UUID, UUID, str, str, int, UUID], ...],
    ) -> int: ...
