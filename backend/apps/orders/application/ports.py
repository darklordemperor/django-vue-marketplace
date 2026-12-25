"""Cross-module outbound ports required by orders use cases."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True, slots=True)
class OrderSkuMetadata:
    """Sellable SKU snapshot fetched from catalog port at checkout."""

    sku_id: UUID
    store_id: UUID
    store_name: str
    product_name: str
    sku_code: str
    unit_price_satang: int
    attributes: dict[str, str]


class OrderCartPort(Protocol):
    """Port reading and clearing a buyer's server cart."""

    def lock_cart(self, user_id: UUID) -> None: ...

    def get_cart_quantities(self, user_id: UUID) -> dict[UUID, int]: ...

    def clear_cart(self, user_id: UUID) -> None: ...


class OrderCatalogPort(Protocol):
    """Port reading live sellable SKU metadata in approved vendor stores."""

    def get_sellable_skus(self, sku_ids: set[UUID]) -> dict[UUID, OrderSkuMetadata]: ...

    def get_platform_catalog_summary(self) -> tuple[int, int]: ...


class OrderInventoryPort(Protocol):
    """Port locking/reserving, committing, releasing, and restocking SKU quantities."""

    def reserve_stock(
        self,
        *,
        order_id: UUID,
        sku_quantities: dict[UUID, int],
        expires_at: datetime,
        actor_user_id: UUID,
    ) -> None: ...

    def commit_stock(self, *, order_id: UUID) -> None: ...

    def release_stock(
        self,
        *,
        order_id: UUID,
        actor_user_id: UUID,
        reason: str,
        sku_ids: set[UUID] | None = None,
    ) -> None: ...

    def restock_refund(
        self,
        *,
        sku_quantities: dict[UUID, int],
        actor_user_id: UUID,
        reason: str,
    ) -> None: ...

    def get_store_stock_health(self, store_id: UUID) -> tuple[int, int, int, int, int]: ...


class OrderVendorPort(Protocol):
    """Port asking the vendors module about stores."""

    def require_store_id_for_orders(self, owner_user_id: UUID) -> UUID:
        """The seller's store. A suspended one may still finish the orders it has."""
        ...

    def get_suspended_store_ids(self, store_ids: set[UUID]) -> set[UUID]: ...

    def quote_shipping_fees(self, goods_satang_by_store: dict[UUID, int]) -> dict[UUID, int]: ...

    def get_platform_vendor_summary(self) -> tuple[int, int, int, int]: ...


class OrderPaymentRefundPort(Protocol):
    """Port recording an idempotent partial refund transaction in payments."""

    def issue_partial_refund(
        self,
        *,
        order_id: UUID,
        sub_order_id: UUID,
        buyer_user_id: UUID,
        amount_satang: int,
        currency: str,
    ) -> None: ...


class OrderNotificationPort(Protocol):
    """Port writing a transactional outbox notification inside the active DB transaction."""

    def enqueue_notification(
        self,
        *,
        topic: str,
        recipient_user_id: UUID,
        category: str,
        title: str,
        body: str,
        action_url: str = "",
        send_email: bool = False,
    ) -> None: ...


class OrderPayoutPort(Protocol):
    """Port recording what a seller earned, and when they may withdraw it."""

    def record_delivered_sale(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        goods_satang: int,
        shipping_fee_satang: int,
        order_number: str,
        release_at: datetime,
    ) -> None: ...

    def hold_for_dispute(self, *, store_id: UUID, sub_order_id: UUID) -> None:
        """Keep the money of a delivered sale until release_earnings."""
        ...

    def release_earnings(self, *, sub_order_id: UUID) -> None: ...

    def record_refund_clawback(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        goods_satang: int,
        shipping_fee_satang: int,
        order_number: str,
    ) -> None: ...


class OrderFlashSalePort(Protocol):
    """Port taking flash-sale quota at checkout and giving it back when an order falls through."""

    def claim_flash_sale_quota(self, *, sku_id: UUID, quantity: int) -> UUID | None:
        """Return the flash-sale item charged, or None when the SKU is not on sale."""
        ...

    def release_flash_sale_quota(self, *, flash_item_id: UUID, quantity: int) -> None: ...
