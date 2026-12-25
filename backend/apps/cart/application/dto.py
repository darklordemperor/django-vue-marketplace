"""Application commands and output DTOs for cart."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class UpsertCartItemCommand:
    """Set exact quantity for a SKU in user's cart (0 removes the SKU)."""

    user_id: UUID
    sku_id: UUID
    quantity: int


@dataclass(frozen=True, slots=True)
class MergeGuestCartLine:
    """Single guest cart item submitted during login/register merge."""

    sku_id: UUID
    quantity: int


@dataclass(frozen=True, slots=True)
class MergeGuestCartCommand:
    """Merge guest browser cart lines into the authenticated user's server cart."""

    user_id: UUID
    lines: tuple[MergeGuestCartLine, ...]


@dataclass(frozen=True, slots=True)
class CartItemViewResult:
    """Enriched cart line item with live unit price, stock, and subtotal."""

    sku_id: UUID
    product_id: UUID
    store_id: UUID
    store_name: str
    product_name: str
    product_slug: str
    sku_code: str
    attributes: dict[str, str]
    unit_price_satang: int
    quantity: int
    available_qty: int
    line_total_satang: int
    is_stock_sufficient: bool


@dataclass(frozen=True, slots=True)
class CartVendorGroupResult:
    """Cart items grouped per vendor store to preview checkout order splitting."""

    store_id: UUID
    store_name: str
    subtotal_satang: int
    shipping_fee_satang: int
    items: tuple[CartItemViewResult, ...]


@dataclass(frozen=True, slots=True)
class CartViewResult:
    """Complete buyer cart projection."""

    total_items: int
    subtotal_satang: int
    shipping_fee_satang: int
    total_satang: int
    vendor_groups: tuple[CartVendorGroupResult, ...]
    items: tuple[CartItemViewResult, ...]
