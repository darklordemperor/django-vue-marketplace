# Shop details and shipping fees

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What does Mali pay for shipping when she buys from two shops?

Each shop sends its own parcel, so each shop charges its own fee. Dao asks ฿50, and nothing for orders of ฿1,000 or more. The shoe shop ships for free.

| | Kettle, ฿600 | Shoes, ฿400 | Total |
| --- | ---: | ---: | ---: |
| Products | 60,000 | 40,000 | 100,000 |
| Shipping | 5,000 | 0 | 5,000 |
| Mali pays, in satang | 65,000 | 40,000 | 105,000 |

[backend/apps/vendors/domain/value_objects.py · L25–29](../../backend/apps/vendors/domain/value_objects.py#L25-L29)

```python
def fee_for(self, goods_satang: int) -> int:
    """The fee for goods worth this much before any coupon."""
    if self.free_from_satang is not None and goods_satang >= self.free_from_satang:
        return 0
    return self.fee_satang
```

The amount is the price of the products before a coupon. So the fee in the cart doesn’t change when Mali enters a coupon at checkout.

## Where does Dao change it?

In **Shop details** in Seller Studio, together with the name and description of the shop. Orders that were already placed keep the name and fee they had. The web address of the shop never changes, so shared links keep working.

A new shop starts with free shipping. The highest fee is ฿10,000.

## How do the cart and checkout stay the same?

Both ask the same query in the vendors module:

[backend/apps/vendors/application/use_cases/queries.py · L78–83](../../backend/apps/vendors/application/use_cases/queries.py#L78-L83)

```python
stores = self._vendor_repo.get_by_ids(set(goods_satang_by_store))
return {
    store_id: stores[store_id].shipping.fee_for(goods_satang)
    for store_id, goods_satang in goods_satang_by_store.items()
    if store_id in stores
}
```

If Dao raises the fee while Mali is on the checkout page, the total no longer matches the one she saw. The API then answers `409 order_total_changed` and the page shows the new total.

## Who gets the fee?

The shop, in full. The 5% commission is only taken from the products. A [refund](refunds.md) of a shipment includes its fee, and a [clawback](payouts.md) takes the fee back too.

## Failure and recovery

If a fee looks wrong on an order, compare it with `seller_sub_orders.shipping_fee_satang`, not with the shop’s current settings. The fee was copied when the order was placed.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave8/test_shop_details.py tests/wave8/test_shipping_fees.py`. Expect the suite to pass. The browser journey is `frontend/e2e/delivery.spec.ts`.

Related · [Coupon allocation](coupons.md) · [Commission and payouts](payouts.md)

---

Previous · [Saved addresses](addresses.md) · Next · [Atomic checkout](checkout.md)
