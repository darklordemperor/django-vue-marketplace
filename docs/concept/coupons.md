# Coupon allocation

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Where does an odd satang of discount go?

Suppose eligible shops total 100 and 200 satang. A fixed discount of 10 gives them 3 and 7 satang. The second shop receives the leftover because its fractional share is larger.

```mermaid
flowchart TD
    A["Eligible subtotal"] --> B["Calculate and cap discount"] --> C["Distribute remainder"]
```

[backend/apps/orders/domain/entities.py · L93–100](../../backend/apps/orders/domain/entities.py#L93-L100)

```python
if coupon.discount_type == CouponDiscountType.PERCENTAGE:
    raw_discount = (eligible_total * coupon.discount_value) // 100
else:
    raw_discount = coupon.discount_value

# Preserve at least 1 satang payable per eligible sub-order
max_allowed = max(0, eligible_total - len(eligible))
total_discount = max(0, min(raw_discount, max_allowed))
```

A percentage uses integer division. The total cap subtracts the number of eligible stores. A store-specific coupon uses only that store for the minimum and allocation.

[backend/apps/orders/application/use_cases/place_order.py · L127–138](../../backend/apps/orders/application/use_cases/place_order.py#L127-L138)

```python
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
```

Checkout normalizes the code, locks its record and consumes a use inside the transaction. Preview is an estimate. The allocation function ranks remainders after flooring shares.

## Failure and recovery

Expiry or another redemption can invalidate the preview. When an unpaid order is cancelled or expires, its coupon use is returned. If only one store is cancelled, the use comes back once no remaining store has a share of the discount. A refund after payment does not return it. Confirm the final discount on the order.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave2`. Expect the suite to pass. Follow the two-store example through addresses, coupons, a partial cancellation and review eligibility.

Related · [Saved addresses](../concept/addresses.md)

---

Previous · [Stock reservations and locks](../concept/stock.md) · Next · [Flash sale quotas](../concept/flash-sales.md)
