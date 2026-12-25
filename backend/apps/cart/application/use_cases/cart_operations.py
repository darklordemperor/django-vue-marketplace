"""Use cases & queries for buyer shopping cart and guest-cart merge."""

from collections import defaultdict
from uuid import UUID

from apps.cart.application.dto import (
    CartItemViewResult,
    CartVendorGroupResult,
    CartViewResult,
    MergeGuestCartCommand,
    UpsertCartItemCommand,
)
from apps.cart.application.ports import CartCatalogPort, CartShippingPort
from apps.cart.domain.entities import Cart
from apps.cart.domain.exceptions import MAX_CART_LINE_QTY, CartSkuUnavailableError
from apps.cart.domain.repositories import CartRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


def _build_cart_view(
    cart: Cart, catalog_port: CartCatalogPort, shipping_port: CartShippingPort
) -> CartViewResult:
    if not cart.items:
        return CartViewResult(
            total_items=0,
            subtotal_satang=0,
            shipping_fee_satang=0,
            total_satang=0,
            vendor_groups=(),
            items=(),
        )
    sku_map = catalog_port.get_sellable_skus({item.sku_id for item in cart.items})
    enriched: list[CartItemViewResult] = []
    by_store: dict[UUID, list[CartItemViewResult]] = defaultdict(list)

    for item in cart.items:
        snap = sku_map.get(item.sku_id)
        if snap is None:
            continue
        line_total = snap.unit_price_satang * item.quantity
        view = CartItemViewResult(
            sku_id=snap.sku_id,
            product_id=snap.product_id,
            store_id=snap.store_id,
            store_name=snap.store_name,
            product_name=snap.product_name,
            product_slug=snap.product_slug,
            sku_code=snap.sku_code,
            attributes=dict(snap.attributes),
            unit_price_satang=snap.unit_price_satang,
            quantity=item.quantity,
            available_qty=snap.available_qty,
            line_total_satang=line_total,
            is_stock_sufficient=snap.available_qty >= item.quantity,
        )
        enriched.append(view)
        by_store[snap.store_id].append(view)

    goods_by_store = {
        store_id: sum(i.line_total_satang for i in items) for store_id, items in by_store.items()
    }
    fees = shipping_port.quote_shipping_fees(goods_by_store)
    groups = tuple(
        CartVendorGroupResult(
            store_id=store_id,
            store_name=store_items[0].store_name,
            subtotal_satang=goods_by_store[store_id],
            shipping_fee_satang=fees.get(store_id, 0),
            items=tuple(store_items),
        )
        for store_id, store_items in by_store.items()
    )
    subtotal_satang = sum(goods_by_store.values())
    shipping_fee_satang = sum(fees.values())
    return CartViewResult(
        total_items=sum(i.quantity for i in enriched),
        subtotal_satang=subtotal_satang,
        shipping_fee_satang=shipping_fee_satang,
        total_satang=subtotal_satang + shipping_fee_satang,
        vendor_groups=groups,
        items=tuple(enriched),
    )


class GetCartQuery:
    """Fetches the authenticated user's cart enriched with live catalog & stock."""

    def __init__(
        self,
        *,
        cart_repo: CartRepository,
        catalog_port: CartCatalogPort,
        shipping_port: CartShippingPort,
    ) -> None:
        self._cart_repo = cart_repo
        self._catalog_port = catalog_port
        self._shipping_port = shipping_port

    def execute(self, user_id: UUID) -> CartViewResult:
        cart = self._cart_repo.get_or_create_for_user(user_id)
        return _build_cart_view(cart, self._catalog_port, self._shipping_port)


class UpsertCartItemUseCase:
    """Adds, updates, or removes (quantity=0) a SKU in the buyer's server cart."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        cart_repo: CartRepository,
        catalog_port: CartCatalogPort,
        shipping_port: CartShippingPort,
    ) -> None:
        self._uow = uow
        self._cart_repo = cart_repo
        self._catalog_port = catalog_port
        self._shipping_port = shipping_port

    def execute(self, cmd: UpsertCartItemCommand) -> CartViewResult:
        if cmd.quantity < 0 or cmd.quantity > MAX_CART_LINE_QTY:
            raise ValidationDomainError(
                f"Cart quantity must be between 0 and {MAX_CART_LINE_QTY}."
            )

        if cmd.quantity == 0:
            with self._uow:
                self._cart_repo.lock_for_user(cmd.user_id)
                cart = self._cart_repo.remove_item(user_id=cmd.user_id, sku_id=cmd.sku_id)
            return _build_cart_view(cart, self._catalog_port, self._shipping_port)

        sku_map = self._catalog_port.get_sellable_skus({cmd.sku_id})
        snap = sku_map.get(cmd.sku_id)
        if snap is None:
            raise CartSkuUnavailableError(
                sku_id=cmd.sku_id,
                message="This SKU is no longer available for purchase.",
            )
        if snap.available_qty < cmd.quantity:
            raise CartSkuUnavailableError(
                sku_id=cmd.sku_id,
                message=(
                    f"Only {snap.available_qty} units of '{snap.sku_code}' are available."
                ),
                available_qty=snap.available_qty,
            )

        with self._uow:
            self._cart_repo.lock_for_user(cmd.user_id)
            cart = self._cart_repo.upsert_item(
                user_id=cmd.user_id,
                sku_id=cmd.sku_id,
                quantity=cmd.quantity,
            )
        return _build_cart_view(cart, self._catalog_port, self._shipping_port)


class RemoveCartItemUseCase:
    """Removes a single SKU from the buyer's cart."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        cart_repo: CartRepository,
        catalog_port: CartCatalogPort,
        shipping_port: CartShippingPort,
    ) -> None:
        self._uow = uow
        self._cart_repo = cart_repo
        self._catalog_port = catalog_port
        self._shipping_port = shipping_port

    def execute(self, *, user_id: UUID, sku_id: UUID) -> CartViewResult:
        with self._uow:
            self._cart_repo.lock_for_user(user_id)
            cart = self._cart_repo.remove_item(user_id=user_id, sku_id=sku_id)
        return _build_cart_view(cart, self._catalog_port, self._shipping_port)


class MergeGuestCartUseCase:
    """Atomically merges guest local-storage cart items into the user's server cart."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        cart_repo: CartRepository,
        catalog_port: CartCatalogPort,
        shipping_port: CartShippingPort,
    ) -> None:
        self._uow = uow
        self._cart_repo = cart_repo
        self._catalog_port = catalog_port
        self._shipping_port = shipping_port

    def execute(self, cmd: MergeGuestCartCommand) -> CartViewResult:
        if not cmd.lines:
            cart = self._cart_repo.get_or_create_for_user(cmd.user_id)
            return _build_cart_view(cart, self._catalog_port, self._shipping_port)

        guest_totals: dict[UUID, int] = defaultdict(int)
        for line in cmd.lines:
            if line.quantity > 0:
                guest_totals[line.sku_id] += line.quantity

        with self._uow:
            self._cart_repo.lock_for_user(cmd.user_id)
            existing = self._cart_repo.get_or_create_for_user(cmd.user_id)
            merged_map = existing.quantity_map()
            all_ids = set(merged_map.keys()) | set(guest_totals.keys())
            sellable_map = self._catalog_port.get_sellable_skus(all_ids)

            final_quantities: dict[UUID, int] = {}
            for sku_id in all_ids:
                snap = sellable_map.get(sku_id)
                if snap is None or snap.available_qty <= 0:
                    continue
                combined = merged_map.get(sku_id, 0) + guest_totals.get(sku_id, 0)
                clamped = min(MAX_CART_LINE_QTY, snap.available_qty, combined)
                if clamped > 0:
                    final_quantities[sku_id] = clamped

            cart = self._cart_repo.replace_items(
                user_id=cmd.user_id,
                quantities=final_quantities,
            )

        return _build_cart_view(cart, self._catalog_port, self._shipping_port)


class LockCartUseCase:
    """Holds a buyer's cart still while checkout turns it into an order.

    Call inside the checkout transaction, before reading the cart.
    """

    def __init__(self, *, cart_repo: CartRepository) -> None:
        self._cart_repo = cart_repo

    def execute(self, user_id: UUID) -> None:
        self._cart_repo.lock_for_user(user_id)


class ClearCartUseCase:
    """Empties all items from a buyer's cart (called directly or after checkout)."""

    def __init__(self, *, cart_repo: CartRepository) -> None:
        self._cart_repo = cart_repo

    def execute(self, user_id: UUID) -> None:
        self._cart_repo.clear_cart(user_id=user_id)


class PreviewGuestCartQuery:
    """Enriches unauthenticated guest cart lines with live prices & vendor grouping."""

    def __init__(
        self, *, catalog_port: CartCatalogPort, shipping_port: CartShippingPort
    ) -> None:
        self._catalog_port = catalog_port
        self._shipping_port = shipping_port

    def execute(self, lines: tuple[ tuple[UUID, int], ... ]) -> CartViewResult:
        import uuid
        from datetime import UTC, datetime

        from apps.cart.domain.entities import CartItem

        merged_qty: dict[UUID, int] = defaultdict(int)
        for sku_id, qty in lines:
            if qty > 0:
                merged_qty[sku_id] = min(MAX_CART_LINE_QTY, merged_qty[sku_id] + qty)

        ephemeral_cart = Cart(
            id=uuid.uuid7(),
            user_id=uuid.uuid7(),
            items=tuple(
                CartItem(id=uuid.uuid7(), sku_id=sid, quantity=q)
                for sid, q in merged_qty.items()
            ),
            updated_at=datetime.now(UTC),
        )
        return _build_cart_view(ephemeral_cart, self._catalog_port, self._shipping_port)
