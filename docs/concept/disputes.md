# Returns and disputes

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Who can approve a refund after delivery?

Mali receives a damaged kettle. A return ticket records her reason for one delivered shipment. The seller can respond and an administrator decides.

```mermaid
flowchart TD
    A["Delivered parcel"] --> B["Buyer ticket"] --> C["Admin decision"] --> D["Reject or refund"]
```

[backend/apps/orders/application/use_cases/disputes.py · L135–140](../../backend/apps/orders/application/use_cases/disputes.py#L135-L140)

```python
if target_sub.fulfillment_status != FulfillmentStatus.DELIVERED:
    raise InvalidOrderStateTransitionError(
        "Disputes can only be opened after shipment is DELIVERED."
    )
if self._dispute_repo.exists_for_sub_order(sub_order_id):
    raise ConflictDomainError("A dispute ticket already exists for this shipment.")
```

Opening a ticket checks delivery and rejects duplicates. A response must come from the approved shop that owns it. The administrator can resolve open or answered tickets.

[backend/apps/orders/application/use_cases/disputes.py · L260–272](../../backend/apps/orders/application/use_cases/disputes.py#L260-L272)

```python
self._payment_refund_port.issue_partial_refund(
    order_id=order.id,
    sub_order_id=target_sub.id,
    buyer_user_id=order.buyer_user_id,
    amount_satang=refund_satang,
    currency=order.currency,
)
self._payout_port.record_refund_clawback(
    store_id=target_sub.store_id,
    sub_order_id=target_sub.id,
    refund_satang=refund_satang,
    order_number=order.order_number,
)
```

Approval restocks the lines, requests the partial refund and records a clawback, a deduction from seller earnings. The parent becomes refunded only when the other shipments are terminal.

## Failure and recovery

A rejected or already resolved ticket cannot be resolved again. Check the ticket, payment row and ledger together before treating an inbox delay as a failed refund.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5`. Expect the suite to pass. Inspect the task-specific assertions for imports, commissions, disputes and sale limits.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Verified purchase reviews](../concept/reviews.md) · Next · [Commission and payouts](../concept/payouts.md)
