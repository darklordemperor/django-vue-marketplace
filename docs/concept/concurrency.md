# Many requests at once

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can correct code still sell one cart twice?

Most of these bugs have the same shape: **read, decide, write**. Each request is right on its own. The trouble starts when a second request reads before the first one writes.

```mermaid
sequenceDiagram
  participant A as Tab A
  participant D as PostgreSQL
  participant B as Tab B
  A->>D: Read cart (1 kettle)
  B->>D: Read cart (1 kettle)
  A->>D: Save order, empty cart
  B->>D: Save order, empty cart
  Note over A,B: Two orders from one cart
```

A transaction alone does not stop this. It makes one request all-or-nothing. PostgreSQL's default level, Read Committed, still lets another request read the old value in between.

## Tool 1: lock the row that everyone shares

[backend/apps/orders/application/use_cases/place_order.py · L70–78](../../backend/apps/orders/application/use_cases/place_order.py#L70-L78)

```python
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

Whoever comes second waits at the lock. It continues when the first one has committed, so it reads the new state. With the same key it finds the first order and returns it. With another key it finds an empty cart.

The place matters: a lock taken after the read protects nothing. The same idea protects stock, orders, coupons and the default [address](addresses.md).

## Tool 2: lock an idea that has no row

[backend/apps/payouts/infrastructure/persistence/repositories.py · L57–67](../../backend/apps/payouts/infrastructure/persistence/repositories.py#L57-L67)

```python
def _lock_wallet(store_id: UUID) -> None:
    """One withdrawal or approval at a time per store, until the transaction ends.

    An approval moves money from the requests table to the ledger. Without this lock a
    balance read halfway through would find the withdrawal in neither.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            [f"payout-wallet:{store_id}"],
        )
```

A seller's balance is not stored. It is added up from two tables, the ledger and the pending requests. An approval moves money from one to the other. Locking the existing rows is not enough, because the approval **adds a new** ledger row. An advisory lock is a lock on a name we choose, here the store's wallet. It only works if every writer asks for it, so both the withdrawal and the approval do.

## Tool 3: let a unique rule decide

[backend/apps/catalog/infrastructure/persistence/repositories.py · L147–150](../../backend/apps/catalog/infrastructure/persistence/repositories.py#L147-L150)

```python
taken = self.find_existing_sku_code({spec.sku_code for spec in skus})
if taken is None:
    raise
raise DuplicateSkuCodeError(taken) from exc
```

For values nobody has yet, like a new SKU code, there is no row to lock. The database's unique rule picks the winner. The code only has to turn that error into a clear 409 instead of a 500.

## Which tool?

| Situation | Use |
| :--- | :--- |
| Everyone changes the same row | Row lock, taken before reading |
| The value is added up from several rows or tables | Advisory lock on a name |
| Two requests create the same new thing | Unique rule, caught and explained |
| One request needs several locks | The same order everywhere, or they can wait for each other forever (a deadlock). Checkout takes cart, stock by SKU, sale item, then coupon |

## Failure and recovery

Six races in this project gave a wrong result or a server error until they were tested. The worst let a seller earning 95,000 satang withdraw 110,000. Reading the code was not enough either: one suspected deadlock turned out to be impossible.

A lock makes others wait, so keep slow work out of it. Payment providers and emails are called by a [worker](../infrastructure/redis-and-celery.md) after the commit.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave6/test_concurrency.py`. Each request gets its own thread and database connection. For the races, a [helper](../../backend/tests/wave6/test_concurrency.py) stops both requests just before a chosen SQL statement, so the race happens every time and not by luck. To see one fail, remove the `lock_cart` line and run it again.

These tests prove correct results, not speed. To measure throughput and tail latency on a local trial stack, see [Concurrent load and speed testing](../development/load-testing.md).

Related · [Stock reservations and locks](stock.md) · [Duplicate checkout requests](retries.md)

---

Previous · [Stock reservations and locks](stock.md) · Next · [Coupon allocation](coupons.md)
