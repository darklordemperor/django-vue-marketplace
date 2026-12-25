# Returns and disputes

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Who can approve a refund after delivery?

Mali receives a damaged kettle. A return ticket records her reason for one shipment. The seller can respond and an administrator decides.

```mermaid
flowchart TD
    A["Delivered or lost parcel"] --> B["Buyer ticket"] --> C["Admin decision"] --> D["Reject or refund"]
```

[backend/apps/orders/domain/entities.py · L190–196](../../backend/apps/orders/domain/entities.py#L190-L196)

```python
def can_buyer_report_problem(self, *, now: datetime) -> bool:
    if self.fulfillment_status == FulfillmentStatus.SHIPPED:
        return now >= (self.shipped_at or self.created_at) + LOST_AFTER
    if self.fulfillment_status == FulfillmentStatus.DELIVERED:
        ends_at = self.return_window_ends_at
        return ends_at is None or now < ends_at
    return False
```

Opening a ticket checks these dates and rejects duplicates. A response must come from the shop that owns it. The administrator can resolve open or answered tickets.

[backend/apps/orders/application/use_cases/disputes.py · L260–276](../../backend/apps/orders/application/use_cases/disputes.py#L260-L276)

```python
# A lost parcel never came back to the shelf, and its seller was never paid
if target_sub.fulfillment_status == FulfillmentStatus.DELIVERED:
    sku_quantities: dict[UUID, int] = defaultdict(int)
    for item in target_sub.items:
        sku_quantities[item.sku_id] += item.quantity
    self._inventory_port.restock_refund(
        sku_quantities=dict(sku_quantities),
        actor_user_id=admin_user_id,
        reason=f"RMA dispute refund for {order.order_number}",
    )
    self._payout_port.record_refund_clawback(
        store_id=target_sub.store_id,
        sub_order_id=target_sub.id,
        goods_satang=target_sub.goods_paid_satang,
        shipping_fee_satang=target_sub.shipping_fee_satang,
        order_number=order.order_number,
    )
```

Approval refunds everything the buyer paid that shop, including shipping. For a delivered parcel it also restocks the lines and records a clawback, a deduction from seller earnings. The parent becomes refunded only when the other shipments are terminal.

## What if the parcel is late or never arrives?

| What happened | What the buyer can do |
| --- | --- |
| Packed, but not shipped 5 days after the order | [Cancel it](refunds.md) and get the money back |
| On its way for 14 days | Report that it never arrived |
| Arrived and fine | Press **I Received It**. The seller is [paid right away](payouts.md) and the time to report a problem ends |
| Arrived with a problem | Report it within 7 days of delivery |

A lost parcel is refunded without restocking, because nothing came back, and without a clawback, because the seller was never paid for it.

A lost parcel can still turn up. If an admin rejected the report and the parcel then arrives broken, the buyer can open one more ticket. In every other case a shipment gets a single decision.

## Failure and recovery

A rejected or already resolved ticket cannot be resolved again. Check the ticket, payment row and ledger together before treating an inbox delay as a failed refund.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5 tests/wave8/test_order_problems.py`. Expect the suite to pass. The second file walks through every row of the table above.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Verified purchase reviews](../concept/reviews.md) · Next · [Commission and payouts](../concept/payouts.md)
