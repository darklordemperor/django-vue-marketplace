# Marketplace analytics

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why does the seller dashboard disagree with the wallet?

Dao sees paid revenue before delivery. A dashboard summarizes order activity while the wallet records earnings and withdrawals. They use different time and status boundaries.

```mermaid
flowchart TD
    A["Order records"] --> B["Status filters"] --> C["Dashboard totals"]
```

[backend/apps/orders/infrastructure/persistence/repositories.py · L261–271](../../backend/apps/orders/infrastructure/persistence/repositories.py#L261-L271)

```python
settled_statuses = [
    FulfillmentStatus.PROCESSING.value,
    FulfillmentStatus.PACKED.value,
    FulfillmentStatus.SHIPPED.value,
    FulfillmentStatus.DELIVERED.value,
]
agg = SellerSubOrderModel.objects.filter(store_id=store_id).aggregate(
    gross_revenue=models.Sum(
        "subtotal_satang",
        filter=models.Q(fulfillment_status__in=settled_statuses),
    ),
```

The seller query scopes shipment subtotals to a store and selects qualifying fulfillment states. Fees and withdrawals are separate ledger events.

[backend/apps/orders/infrastructure/persistence/repositories.py · L310–316](../../backend/apps/orders/infrastructure/persistence/repositories.py#L310-L316)

```python
agg = OrderModel.objects.aggregate(
    paid_gmv=models.Sum(
        "total_satang",
        filter=models.Q(status=OrderStatus.PAID.value),
    ),
    total=models.Count("id"),
    paid=models.Count("id", filter=models.Q(status=OrderStatus.PAID.value)),
```

Platform gross merchandise value uses paid parent orders. The same aggregation counts pending and overdue work. A multi-store order contributes one parent.

## Failure and recovery

Partial refunds can leave a paid parent. Do not reconcile the ledger solely from this total. Compare shipment discounts, delivery status, refund entries and pending payouts for the same store.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase4`. Expect the suite to pass. Compare the cache, expiry, analytics and scale assertions with the relevant branch above.

Related · [Unpaid order expiry](../concept/expiry.md)

---

Previous · [Unread messages](../concept/notification-bell.md) · Next · [Local infrastructure](../infrastructure/infra-overview.md)
