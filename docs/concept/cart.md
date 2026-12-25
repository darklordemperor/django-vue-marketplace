# Guest cart and sign-in

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What happens when the same item is already in both carts?

Mali adds a second kettle while signed out. The browser keeps guest lines locally. Login and registration ask the cart store to combine them with her account.

```mermaid
flowchart TD
    A["Local lines"] --> B["Authenticated merge"] --> C["Available quantities"]
```

[frontend/src/features/cart/presentation/stores/cart.store.ts · L66–77](../../frontend/src/features/cart/presentation/stores/cart.store.ts#L66-L77)

```ts
async function mergeAfterAuth(): Promise<void> {
  isLoading.value = true
  errorMessage.value = null
  try {
    const { mergeGuestCartOnAuthUseCase } = getContainer()
    cartView.value = await mergeGuestCartOnAuthUseCase.execute()
  } catch {
    await loadCart()
  } finally {
    isLoading.value = false
  }
}
```

The store delegates to a merge use case. On failure it tries loading the cart, so a visible cart alone does not prove the merge succeeded.

[backend/apps/cart/application/use_cases/cart_operations.py · L215–228](../../backend/apps/cart/application/use_cases/cart_operations.py#L215-L228)

```python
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
```

The server combines quantities by SKU, skips unavailable items and caps the result at available stock and the 99-unit line limit. A normal quantity update to zero removes the line.

## Failure and recovery

The merge does not reserve stock. Compare quantities after sign-in and before placing an order. An additive merge should not be blindly repeated after a lost reply.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Wishlist restock alerts](../concept/wishlist.md) · Next · [Shared cart state](../architecture/cart-state.md)
