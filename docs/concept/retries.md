# Duplicate checkout requests

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## How can Mali tell whether a timed-out checkout succeeded?

An idempotency key identifies one attempt across repeated requests. The checkout page creates one key for its lifetime. A reload creates another.

```mermaid
flowchart TD
    A["Same buyer and key"] --> B["Look up saved order"] --> C["Return previous result"]
```

[backend/apps/orders/application/use_cases/place_order.py · L65–74](../../backend/apps/orders/application/use_cases/place_order.py#L65-L74)

```python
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
```

The lookup precedes reading the now-empty cart. A completed retry returns the stored result without comparing every submitted field. The trimmed key must be 6 to 120 characters.

[backend/apps/orders/infrastructure/persistence/models.py · L46–49](../../backend/apps/orders/infrastructure/persistence/models.py#L46-L49)

```python
models.UniqueConstraint(
    fields=["buyer_user_id", "idempotency_key"],
    name="orders_buyer_idempotency_uniq",
),
```

Uniqueness is scoped to the buyer in PostgreSQL. It prevents a second committed row for that pair even if two callers both miss the lookup.

## Failure and recovery

The [checkout page](../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue) reuses its key while mounted. A double click gets the same order twice: the second request [waits for the cart lock](concurrency.md) and then finds the first one’s order. After a timeout, check Orders. Never reuse an old key for a different purchase.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Atomic checkout](../concept/checkout.md) · Next · [Stock reservations and locks](../concept/stock.md)
