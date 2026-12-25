# Wishlist restock alerts

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why did a second restock produce no alert?

Mali asks to hear when a product returns. The option belongs to the product even though inventory changes one variant at a time.

```mermaid
flowchart TD
    A["Seller stock change"] --> B["Zero to available"] --> C["Consume subscriptions"] --> D["Inbox event"]
```

[backend/apps/inventory/application/use_cases/adjust_stock.py · L54–63](../../backend/apps/inventory/application/use_cases/adjust_stock.py#L54-L63)

```python
if (
    current.available_qty == 0
    and saved_item.available_qty > 0
    and self._restock_alert_port is not None
):
    self._restock_alert_port.notify_back_in_stock(
        sku_id=saved_item.sku_id,
        sku_code=saved_item.sku_code,
        product_name=saved_item.product_name,
    )
```

A seller adjustment checks the availability transition before notifying. An increase from an already positive balance does not qualify.

[backend/apps/catalog/infrastructure/persistence/repositories.py · L583–592](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L583-L592)

```python
    WishlistItemModel.objects.select_for_update()
    .filter(product_id=sku_rec.product_id, notify_back_in_stock=True)
    .values_list("id", "user_id")
)
if not entries:
    return (slug, ())
entry_ids = [eid for eid, _ in entries]
user_ids = tuple(uid for _, uid in entries)
WishlistItemModel.objects.filter(id__in=entry_ids).update(notify_back_in_stock=False)
return (slug, user_ids)
```

The repository locks matching subscriptions and clears their notification flag. The saved favorite remains. Another alert requires another opt-in.

## Failure and recovery

Do not infer that every reservation release uses this adjustment path. If no message appears, compare the variant transition, opt-in and outbox processing separately.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave4`. Expect the suite to pass. Compare the typo query with the zero-stock alert fixture.

Related · [Search and suggestions](../concept/search.md)

---

Previous · [Seller CSV imports](../concept/csv-import.md) · Next · [Guest cart and sign-in](../concept/cart.md)
