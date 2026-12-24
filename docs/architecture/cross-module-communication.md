# Cross-Module Communication

[← Docs index](../README.md)

In a modular monolith, modules run in one process and share one database, but they must behave as if they were separate services. This page explains how modules talk to each other without breaking that isolation.

## Rule

A module may **only** call another module through that module's `container.py` (its application layer). It must never:

- import another module's `infrastructure` (ORM models, repositories),
- query another module's tables,
- add a foreign key to another module's table (cross-module references are plain `UUIDField`s).

The fourth rule in `test_clean_arch_boundaries.py` fails the build if this happens.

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

Two modules can depend on each other (for example `orders → payments` and `payments → orders`). To avoid circular imports at load time, adapters import the other container **inside the method**:

```python
class OrderPayoutAdapter:
    def record_delivered_sale(self, *, store_id, sub_order_id, net_sale_satang, order_number):
        from apps.payouts.container import PayoutsContainer  # lazy import
        PayoutsContainer.record_delivered_sale_use_case().execute(...)
```

## Transactions across modules

Because everything runs in one process and one database, a use case's `UnitOfWork` covers all adapter calls made inside it. For example, during checkout the stock reservation, flash-sale quota claim, coupon usage increment, and order rows all commit or roll back together.

This is a key advantage over microservices, which would need sagas or two-phase commit for the same guarantee.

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
  D->>N: ProcessOutboxEventUseCase → INSERT notification
```

- If the transaction rolls back, the event row disappears too, so no "ghost" notifications are sent.
- Delivery runs in-process on commit. A Celery task `notifications.process_outbox_event` exists for running it in a worker instead.

Topics currently emitted: `order.paid`, `sub_order.fulfillment_updated`, `dispute.resolved`, and back-in-stock alerts from `inventory` → `catalog` wishlist subscribers.

## When to extract a microservice

The ports are already the seams. To extract, for example, `payouts`:

1. Replace `OrderPayoutAdapter` with an HTTP or message-queue client.
2. Move the outbox delivery to a real broker.
3. Move `payout_*` tables to their own database.

No use case in `orders` would need to change.
