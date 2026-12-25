"""Gives back the coupon use and flash-sale quota taken by an order that falls through."""

from collections.abc import Iterable

from apps.orders.application.ports import OrderFlashSalePort
from apps.orders.domain.entities import Order, SellerSubOrder
from apps.orders.domain.repositories import CouponRepository


class PromotionReleaser:
    """Call inside the transaction that closes the sub-orders, before their status changes.

    The caller must hold the order's row lock. Only pass sub-orders that are still open, so
    each promotion is given back once.
    """

    def __init__(
        self,
        *,
        flash_sale_port: OrderFlashSalePort,
        coupon_repo: CouponRepository,
    ) -> None:
        self._flash_sale_port = flash_sale_port
        self._coupon_repo = coupon_repo

    def release_flash_quota(self, sub_orders: Iterable[SellerSubOrder]) -> None:
        """Return quota for units that go back on sale (same SKU order as checkout locks)."""
        claimed = [
            (str(item.sku_id), item.flash_sale_item_id, item.quantity)
            for sub in sub_orders
            for item in sub.items
            if item.flash_sale_item_id is not None
        ]
        for _, flash_item_id, quantity in sorted(claimed):
            self._flash_sale_port.release_flash_sale_quota(
                flash_item_id=flash_item_id,
                quantity=quantity,
            )

    def release_unpaid(self, order: Order, closing: tuple[SellerSubOrder, ...]) -> None:
        """Return quota, plus the coupon use once no remaining store is discounted by it."""
        self.release_flash_quota(closing)
        closing_ids = {sub.id for sub in closing}
        coupon_was_used_here = any(sub.discount_satang > 0 for sub in closing)
        coupon_still_used = any(
            sub.discount_satang > 0 for sub in order.open_sub_orders if sub.id not in closing_ids
        )
        if order.coupon_code and coupon_was_used_here and not coupon_still_used:
            self._coupon_repo.decrement_used_count(order.coupon_code)
