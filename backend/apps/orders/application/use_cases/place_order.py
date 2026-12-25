"""Use case: Atomic multi-vendor checkout, stock reservation & order splitting."""

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from uuid import UUID

from apps.orders.application.dto import OrderDetailResult, PlaceOrderCommand
from apps.orders.application.ports import (
    OrderCartPort,
    OrderCatalogPort,
    OrderFlashSalePort,
    OrderInventoryPort,
    OrderVendorPort,
)
from apps.orders.domain.entities import allocate_discount_across_sub_orders
from apps.orders.domain.exceptions import (
    EmptyCheckoutError,
    OrderSkuUnavailableError,
    OrderTotalChangedError,
)
from apps.orders.domain.repositories import (
    CouponRepository,
    NewOrderItemSpec,
    NewSubOrderSpec,
    OrderRepository,
)
from apps.orders.domain.value_objects import ShippingAddressSnapshot
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError

RESERVATION_TTL_MINUTES = 15


class PlaceOrderUseCase:
    """Orchestrates cart snapshot, coupon row-locking, SKU stock locks, and order splitting."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        order_repo: OrderRepository,
        cart_port: OrderCartPort,
        catalog_port: OrderCatalogPort,
        inventory_port: OrderInventoryPort,
        vendor_port: OrderVendorPort,
        coupon_repo: CouponRepository | None = None,
        flash_sale_port: OrderFlashSalePort | None = None,
    ) -> None:
        self._uow = uow
        self._order_repo = order_repo
        self._cart_port = cart_port
        self._catalog_port = catalog_port
        self._inventory_port = inventory_port
        self._vendor_port = vendor_port
        self._coupon_repo = coupon_repo
        self._flash_sale_port = flash_sale_port

    def execute(self, cmd: PlaceOrderCommand) -> OrderDetailResult:
        cleaned_key = cmd.idempotency_key.strip()
        if len(cleaned_key) < 6 or len(cleaned_key) > 120:
            raise ValidationDomainError("idempotency_key must be 6-120 characters.")

        address = ShippingAddressSnapshot(
            recipient_name=cmd.recipient_name.strip(),
            phone=cmd.phone.strip(),
            address_line=cmd.address_line.strip(),
            province=cmd.province.strip(),
            postal_code=cmd.postal_code.strip(),
        )

        with self._uow:
            # Locked first, so a double click or second tab waits and then finds the first
            # one's order, or an empty cart
            self._cart_port.lock_cart(cmd.buyer_user_id)
            existing = self._order_repo.get_by_idempotency_key(
                buyer_user_id=cmd.buyer_user_id,
                idempotency_key=cleaned_key,
            )
            if existing is not None:
                return OrderDetailResult.from_entity(existing)

            cart_quantities = self._cart_port.get_cart_quantities(cmd.buyer_user_id)
            if not cart_quantities:
                raise EmptyCheckoutError()

            sku_map = self._catalog_port.get_sellable_skus(set(cart_quantities.keys()))
            for sku_id in cart_quantities:
                if sku_id not in sku_map:
                    raise OrderSkuUnavailableError(sku_id)

            order_id = uuid.uuid7()
            order_number = f"ORD-{order_id.hex[-10:].upper()}"
            expires_at = datetime.now(UTC) + timedelta(minutes=RESERVATION_TTL_MINUTES)

            # Lock StockItem rows in deterministic sorted order and create TTL reservations
            self._inventory_port.reserve_stock(
                order_id=order_id,
                sku_quantities=cart_quantities,
                expires_at=expires_at,
                actor_user_id=cmd.buyer_user_id,
            )
            flash_item_ids: dict[UUID, UUID | None] = {}
            if self._flash_sale_port is not None:
                for sku_id, qty in sorted(cart_quantities.items(), key=lambda x: str(x[0])):
                    flash_item_ids[sku_id] = self._flash_sale_port.claim_flash_sale_quota(
                        sku_id=sku_id, quantity=qty
                    )

            # Split items per vendor store with immutable price/attribute snapshots
            grouped_items: dict[UUID, list[NewOrderItemSpec]] = defaultdict(list)
            store_names: dict[UUID, str] = {}
            for sku_id, qty in cart_quantities.items():
                meta = sku_map[sku_id]
                store_names[meta.store_id] = meta.store_name
                grouped_items[meta.store_id].append(
                    NewOrderItemSpec(
                        sku_id=meta.sku_id,
                        product_name=meta.product_name,
                        sku_code=meta.sku_code,
                        variant_attributes=dict(meta.attributes),
                        unit_price_satang=meta.unit_price_satang,
                        quantity=qty,
                        line_total_satang=meta.unit_price_satang * qty,
                        flash_sale_item_id=flash_item_ids.get(sku_id),
                    )
                )

            sub_subtotals = {
                sid: sum(i.line_total_satang for i in items)
                for sid, items in grouped_items.items()
            }
            applied_code = ""
            total_discount = 0
            per_store_discounts: dict[UUID, int] = {sid: 0 for sid in grouped_items}
            raw_coupon_code = cmd.coupon_code.strip().upper()
            if raw_coupon_code:
                if self._coupon_repo is None:
                    raise ValidationDomainError("Coupons are not enabled.")
                coupon = self._coupon_repo.get_for_update_by_code(raw_coupon_code)
                if coupon is None:
                    raise ValidationDomainError(f"Coupon '{raw_coupon_code}' does not exist.")
                total_discount, per_store_discounts = allocate_discount_across_sub_orders(
                    sub_subtotals=sub_subtotals,
                    coupon=coupon,
                    now=datetime.now(UTC),
                )
                self._coupon_repo.increment_used_count(coupon.id)
                applied_code = coupon.code

            # On the price before the discount, like the cart page shows it
            shipping_fees = self._vendor_port.quote_shipping_fees(sub_subtotals)
            sub_specs = tuple(
                NewSubOrderSpec(
                    store_id=sid,
                    store_name=store_names[sid],
                    subtotal_satang=sub_subtotals[sid],
                    discount_satang=per_store_discounts.get(sid, 0),
                    shipping_fee_satang=shipping_fees.get(sid, 0),
                    items=tuple(items),
                )
                for sid, items in grouped_items.items()
            )
            gross_total = sum(sub.subtotal_satang for sub in sub_specs)
            total_satang = max(1, gross_total - total_discount) + sum(shipping_fees.values())
            if cmd.expected_total_satang not in (None, total_satang):
                raise OrderTotalChangedError(total_satang)

            created_order = self._order_repo.create_split_order(
                order_id=order_id,
                order_number=order_number,
                buyer_user_id=cmd.buyer_user_id,
                total_satang=total_satang,
                coupon_code=applied_code,
                discount_satang=total_discount,
                currency="THB",
                shipping_address=address,
                idempotency_key=cleaned_key,
                reservation_expires_at=expires_at,
                sub_orders=sub_specs,
            )
            self._cart_port.clear_cart(cmd.buyer_user_id)

        return OrderDetailResult.from_entity(created_order)
