"""Adapter bridging CartShippingPort to the vendors module."""

from uuid import UUID

from apps.vendors.container import VendorsContainer


class CartShippingAdapter:
    """Asks the same query as checkout, so the cart shows the total buyers will pay."""

    def quote_shipping_fees(self, goods_satang_by_store: dict[UUID, int]) -> dict[UUID, int]:
        return VendorsContainer.quote_shipping_fees_query().execute(goods_satang_by_store)
