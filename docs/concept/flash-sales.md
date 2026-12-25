# Flash sale quotas

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can a visible deal fail during checkout?

A shop offers three discounted kettles. The catalog uses server time and remaining quantity to choose a price. The countdown in the browser cannot reserve a deal.

```mermaid
flowchart TD
    A["Lock active sale item"] --> B["Update SQL count"] --> C["Check Redis counter"] --> D["Continue checkout"]
```

[backend/apps/catalog/infrastructure/persistence/csv_and_flash_sales_repo.py · L275–284](../../backend/apps/catalog/infrastructure/persistence/csv_and_flash_sales_repo.py#L275-L284)

```python
prev_sold = int(rec.sold_count)
if quantity > int(rec.per_user_limit):
    raise ConflictDomainError(
        f"Flash sale purchase limit is {rec.per_user_limit} units per order."
    )
if prev_sold + quantity > int(rec.quota_limit):
    raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
rec.sold_count = prev_sold + quantity
rec.save(update_fields=["sold_count", "updated_at"])
return (rec.id, int(rec.quota_limit), prev_sold)
```

The database checks the quantity against per_user_limit for this order and the campaign quota. It saves the new count first and returns the previous value to seed the counter.

[backend/apps/catalog/application/use_cases/csv_and_flash_sales.py · L414–425](../../backend/apps/catalog/application/use_cases/csv_and_flash_sales.py#L414-L425)

```python
claimed = self._repo.claim_flash_quota_db(sku_id=sku_id, quantity=quantity, now=now)
if claimed is None:
    return None
flash_item_id, quota_limit, prev_sold = claimed
allowed = self._gate.try_claim_quota(
    flash_item_id=flash_item_id,
    quantity=quantity,
    quota_limit=quota_limit,
    current_db_sold=prev_sold,
)
if not allowed:
    raise ConflictDomainError("Flash sale quota for this SKU has sold out.")
```

The use case then calls the gate. A refusal raises a conflict and unwinds the SQL transaction. The gate subtracts its own excess increment.

## Failure and recovery

A later failure such as an invalid coupon can roll SQL back after a successful Redis increment. The next claim notices that Redis is ahead and resets it from the locked database count, so no quota is lost.

Quota follows stock: whenever a cancellation, expiry or refund puts units back on sale, their quota comes back too. Orders placed before this was added don’t record their sale item and return none.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5`. Expect the suite to pass. Inspect the task-specific assertions for imports, commissions, disputes and sale limits.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Coupon allocation](../concept/coupons.md) · Next · [Mock payment attempts](../concept/payments.md)
