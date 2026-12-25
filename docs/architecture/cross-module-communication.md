# Cross-module communication

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## How does checkout ask inventory to hold stock?

The orders team needs a reservation without duplicating stock calculations. A port describes the request and an adapter forwards it to the owning module.

[backend/apps/orders/application/use_cases/place_order.py · L97–102](../../backend/apps/orders/application/use_cases/place_order.py#L97-L102)

```python
self._inventory_port.reserve_stock(
    order_id=order_id,
    sku_quantities=cart_quantities,
    expires_at=expires_at,
    actor_user_id=cmd.buyer_user_id,
)
```

Checkout passes an order identifier, deadline and quantities. These are internal arguments, with no second HTTP session.

[backend/apps/orders/infrastructure/adapters/module_adapters.py · L67–72](../../backend/apps/orders/infrastructure/adapters/module_adapters.py#L67-L72)

```python
InventoryContainer.reserve_order_stock_use_case().execute(
    order_id=order_id,
    lines=lines,
    expires_at=expires_at,
    actor_user_id=actor_user_id,
)
```

The adapter calls the inventory container in the same process and database transaction. An exception can unwind checkout.

## Failure and recovery

A port does not give an independent retry or timeout. A slow lock holds up the web request. Check the entire transaction before replaying any write.

## Reference

In a modular monolith, modules run in one process and share one database, but they must behave as if they were separate services. This page explains how modules talk to each other without breaking that isolation.

## Rule

A module should call another module through its `container.py` (its application layer). It must never:

- import another module's `infrastructure` (ORM models, repositories),
- query another module's tables,
- add a foreign key to another module's table (cross-module references are plain `UUIDField`s).

The fourth boundary test checks cross-module infrastructure imports. It cannot enforce table ownership in raw SQL.

## Ports and adapters

```mermaid
flowchart LR
  subgraph orders
    UC["PlaceOrderUseCase"] --> Port["OrderInventoryPort (Protocol)"]
    Adapter["OrderInventoryAdapter"] -. implements .-> Port
  end
  subgraph inventory
    IC["InventoryContainer"] --> RUC["ReserveOrderStockUseCase"]
  end
  Adapter --> IC
```

1. The **consumer** declares what it needs as a `Protocol` in `application/ports.py` (e.g. `OrderInventoryPort.reserve_stock()`).
2. The consumer's `infrastructure/adapters/module_adapters.py` implements the port by calling the **provider's container**.
3. The consumer's `container.py` injects the adapter into the use case.

The use case only sees the port, so it can be tested with a fake.

### Ports used by `orders`

| Port | Adapter calls | Used for |
| :--- | :--- | :--- |
| `OrderCartPort` | `CartContainer` | Read and clear the buyer's cart |
| `OrderCatalogPort` | `CatalogContainer` | Sellable SKUs and prices (flash sale applied) |
| `OrderInventoryPort` | `InventoryContainer` | Reserve, commit, release, restock |
| `OrderVendorPort` | `VendorsContainer` | Resolve the seller's approved store |
| `OrderPaymentRefundPort` | `PaymentsContainer` | Partial refunds |
| `OrderPayoutPort` | `PayoutsContainer` | Ledger on delivery and refund clawback |
| `OrderFlashSalePort` | `CatalogContainer` | Claim flash-sale quota at checkout |
| `OrderNotificationPort` | `NotificationsContainer` | Write outbox events |

## Avoiding circular imports

Two modules can depend on each other (for example `orders → payments` and `payments → orders`). To avoid circular imports at load time, adapters import the other container **inside the method**. See the [order adapters](../../backend/apps/orders/infrastructure/adapters/module_adapters.py).

## Transactions across modules

Because everything runs in one process and one database, a use case's `UnitOfWork` covers all adapter calls made inside it. For example, during checkout the stock reservation, PostgreSQL sale counter, coupon usage increment, and order rows all commit or roll back together.

Redis changes are outside the SQL rollback boundary, but the quota counter corrects itself on the next claim. See [Flash sale quotas](../concept/flash-sales.md).

## Transactional outbox (notifications)

Side effects that should happen **only after commit** use the outbox pattern:

```mermaid
sequenceDiagram
  participant UC as Use case (in transaction)
  participant OB as outbox_events table
  participant TX as PostgreSQL commit
  participant D as TransactionalOutboxDispatcher
  participant N as notifications table
  UC->>OB: INSERT event (same transaction)
  UC->>TX: commit
  TX-->>D: transaction.on_commit
  D->>N: Celery task → INSERT notification
```

- If the transaction rolls back, the event row disappears too, so no "ghost" notifications are sent.
- On commit the Celery task `notifications.process_outbox_event` is queued. If that is lost, `notifications.redeliver_outbox_events` finds the saved event within about a minute.

Topics currently emitted: `order.paid`, `sub_order.fulfillment_updated`, `dispute.resolved`, `inventory.low_stock`, and back-in-stock alerts from `inventory` → `catalog` wishlist subscribers.

## When to extract a microservice

The ports are already the seams. To extract, for example, `payouts`:

1. Replace `OrderPayoutAdapter` with an HTTP or message-queue client.
2. Move the outbox delivery to a real broker.
3. Move `payout_*` tables to their own database.

This proposal would require a new failure policy for remote calls and partial commits.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Backend structure](../architecture/backend-structure.md) · Next · [Frontend structure](../architecture/frontend-structure.md)
