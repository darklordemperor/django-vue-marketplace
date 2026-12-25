# Editing a product

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What if two people edit the same product, or the price changes while a buyer checks out?

Dao opens a product on a laptop and on a phone. Both pages show the old price. Without a check, the page saved last silently undoes the other one.

Every product has a `version` number that goes up with each edit. The editor sends back the version it opened. If the product has a newer one, nothing is saved and Dao is asked to load the product again.

```mermaid
flowchart TD
    A["Open product, version 4"] --> B["Save: update only where version = 4"]
    B -->|1 row updated| C["Saved, now version 5"]
    B -->|0 rows updated| D["409 product_changed: load it again"]
```

[backend/apps/catalog/application/use_cases/edit_product.py · L61–81](../../backend/apps/catalog/application/use_cases/edit_product.py#L61-L81)

```python
updated = self._catalog_repo.update_product_details(
    product_id=product.id,
    expected_version=cmd.expected_version,
    name=name,
    description=(
        product.description if cmd.description is None else cmd.description.strip()
    ),
    category_id=cmd.category_id or product.category_id,
    sku_prices=sku_prices,
)
if updated is None:
    raise ProductChangedError()

# After the save: the changed SKU rows are locked now, so no new sale can slip in
sale_prices = self._flash_repo.get_highest_sale_price_map(
    sku_ids=set(sku_prices), now=datetime.now(UTC)
)
for sku in updated.skus:
    sale_price = sale_prices.get(sku.id)
    if sale_price is not None and sku.price_satang <= sale_price:
        raise PriceBelowFlashSaleError(sku.sku_code, sale_price)
```

This is *optimistic locking*: nobody waits while a product is open, and a clash shows up when saving. The use case also refuses a price at or below a running or planned flash sale price (`price_below_flash_sale`).

## What happens to existing orders and links?

- Orders keep their own copy of the name and price.
- The web address of the product stays the same after a rename.
- The checkout page sends the total that the buyer saw. If a price changed in the meantime, the API answers `409 order_total_changed` and the page shows the new total. Nobody pays a price they didn’t see.

## Failure and recovery

After `product_changed`, reload and make the edit again. All parts of an edit are saved together or not at all.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave7/test_edit_product.py`. Expect the suite to pass. The browser journey is `frontend/e2e/edit-product.spec.ts`.

Related · [Many requests at once](concurrency.md) · [Flash sale quotas](flash-sales.md)

---

Previous · [Product images](images.md) · Next · [Seller CSV imports](csv-import.md)
