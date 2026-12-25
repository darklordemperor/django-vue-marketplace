# Stock reservations and locks

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What if two shoppers want the last kettle?

A reservation moves units out of available stock until payment or release. A row lock makes another writer wait while the first transaction decides.

```mermaid
flowchart TD
    A["Sorted SKU locks"] --> B["Available stock check"] --> C["Active reservation"]
```

[backend/apps/inventory/infrastructure/persistence/repositories.py · L134–141](../../backend/apps/inventory/infrastructure/persistence/repositories.py#L134-L141)

```python
sorted_lines = sorted(lines, key=lambda item: str(item.sku_id))
sku_ids = [line.sku_id for line in sorted_lines]
locked_records = {
    rec.sku_id: rec
    for rec in StockItemModel.objects.select_for_update()
    .filter(sku_id__in=sku_ids)
    .order_by("sku_id")
}
```

Sorting by SKU gives competing baskets a common lock order. It reduces deadlock risk. Availability on the product page is only an earlier observation.

[backend/apps/inventory/infrastructure/persistence/repositories.py · L192–198](../../backend/apps/inventory/infrastructure/persistence/repositories.py#L192-L198)

```python
for res in active_res:
    item_rec = locked_items[res.stock_item_id]
    updated = InventoryMapper.stock_to_domain(item_rec).commit_reservation(res.quantity)
    item_rec.reserved_qty = updated.reserved_qty
    item_rec.save(update_fields=["reserved_qty", "updated_at"])
    res.status = ReservationStatus.COMMITTED.value
    res.save(update_fields=["status", "updated_at"])
```

Payment consumes active holds and reduces reserved quantity. Release instead restores available units. Both paths select active reservations before changing them.

## Failure and recovery

Large overlapping carts may wait. A conflict requires a fresh cart check. The [concurrency tests](concurrency.md) send 14 buyers after 10 units and check that exactly 10 succeed. They do not measure throughput.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Duplicate checkout requests](../concept/retries.md) · Next · [Many requests at once](../concept/concurrency.md)
