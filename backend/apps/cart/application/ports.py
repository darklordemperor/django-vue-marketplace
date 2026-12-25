"""Outbound cross-module ports required by cart use cases."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CartSkuSnapshot:
    """Live sellable SKU metadata read through the catalog port."""

    sku_id: UUID
    product_id: UUID
    store_id: UUID
    store_name: str
    product_name: str
    product_slug: str
    sku_code: str
    unit_price_satang: int
    attributes: dict[str, str]
    available_qty: int


class CartCatalogPort(Protocol):
    """Port batch-fetching live SKU metadata and stock availability."""

    def get_sellable_skus(self, sku_ids: set[UUID]) -> dict[UUID, CartSkuSnapshot]: ...


class CartShippingPort(Protocol):
    """Port asking each store what it charges to ship goods worth the given amount."""

    def quote_shipping_fees(self, goods_satang_by_store: dict[UUID, int]) -> dict[UUID, int]: ...
