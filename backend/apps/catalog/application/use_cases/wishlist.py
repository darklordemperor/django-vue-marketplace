"""Use cases & queries for search autocomplete, buyer wishlist, and back-in-stock alerts."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.catalog.application.dto import ProductSummaryResult
from apps.catalog.application.ports import (
    CatalogInventoryPort,
    CatalogVendorPort,
    MediaStoragePort,
)
from apps.catalog.application.use_cases.queries import _build_summaries
from apps.catalog.domain.entities import AutocompleteSuggestion
from apps.catalog.domain.repositories import CatalogRepository, WishlistRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


@dataclass(frozen=True, slots=True)
class WishlistEntryResult:
    """Enriched buyer wishlist item combining product card summary + alert flag."""

    id: UUID
    product_id: UUID
    notify_back_in_stock: bool
    created_at: datetime
    product: ProductSummaryResult


class AutocompleteCatalogQuery:
    """Fast pg_trgm typo-tolerant autocomplete query."""

    def __init__(self, *, catalog_repo: CatalogRepository) -> None:
        self._catalog_repo = catalog_repo

    def execute(self, *, term: str, limit: int = 6) -> tuple[AutocompleteSuggestion, ...]:
        return self._catalog_repo.autocomplete_active_products(term=term, limit=limit)


class ListBuyerWishlistQuery:
    """Lists buyer's saved wishlist products with live stock & vendor info."""

    def __init__(
        self,
        *,
        wishlist_repo: WishlistRepository,
        vendor_port: CatalogVendorPort,
        inventory_port: CatalogInventoryPort,
        media_storage: MediaStoragePort | None = None,
    ) -> None:
        self._wishlist_repo = wishlist_repo
        self._vendor_port = vendor_port
        self._inventory_port = inventory_port
        self._media_storage = media_storage

    def execute(self, user_id: UUID) -> tuple[WishlistEntryResult, ...]:
        pairs = self._wishlist_repo.list_for_user(user_id)
        if not pairs:
            return ()
        products = tuple(prod for _, prod in pairs)
        summaries = _build_summaries(
            products,
            vendor_port=self._vendor_port,
            inventory_port=self._inventory_port,
            media_storage=self._media_storage,
        )
        return tuple(
            WishlistEntryResult(
                id=item.id,
                product_id=item.product_id,
                notify_back_in_stock=item.notify_back_in_stock,
                created_at=item.created_at,
                product=summary,
            )
            for (item, _), summary in zip(pairs, summaries, strict=True)
        )


class UpsertWishlistItemUseCase:
    """Adds a product to buyer wishlist or updates its back-in-stock alert preference."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        wishlist_repo: WishlistRepository,
    ) -> None:
        self._uow = uow
        self._wishlist_repo = wishlist_repo

    def execute(
        self,
        *,
        user_id: UUID,
        product_id: UUID,
        notify_back_in_stock: bool = False,
    ) -> tuple[UUID, UUID, bool]:
        with self._uow:
            saved = self._wishlist_repo.upsert_item(
                user_id=user_id,
                product_id=product_id,
                notify_back_in_stock=notify_back_in_stock,
            )
        return (saved.id, saved.product_id, saved.notify_back_in_stock)


class RemoveWishlistItemUseCase:
    """Removes a product from the authenticated buyer's wishlist."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        wishlist_repo: WishlistRepository,
    ) -> None:
        self._uow = uow
        self._wishlist_repo = wishlist_repo

    def execute(self, *, user_id: UUID, product_id: UUID) -> bool:
        with self._uow:
            return self._wishlist_repo.remove_item(user_id=user_id, product_id=product_id)


class PopBackInStockSubscribersUseCase:
    """Cross-module use case returning and clearing users subscribed to a restocked SKU."""

    def __init__(self, *, wishlist_repo: WishlistRepository) -> None:
        self._wishlist_repo = wishlist_repo

    def execute(self, sku_id: UUID) -> tuple[str, tuple[UUID, ...]]:
        return self._wishlist_repo.pop_back_in_stock_subscribers_for_sku(sku_id)
