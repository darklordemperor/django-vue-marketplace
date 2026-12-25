# Order and shipment states

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why is an order paid while shoes are still in transit?

Payment and shipping have different states. A state machine lists which change is allowed next. One shop can deliver while another is still packing.

[backend/apps/orders/domain/entities.py · L235–247](../../backend/apps/orders/domain/entities.py#L235-L247)

```python
"""Validate and apply seller fulfillment transition."""
expected_next = _ALLOWED_SELLER_TRANSITIONS.get(self.fulfillment_status)
if expected_next != target_status:
    raise InvalidOrderStateTransitionError(
        f"Cannot transition sub-order from '{self.fulfillment_status.value}' "
        f"to '{target_status.value}'."
    )

cleaned_tracking = tracking_number.strip()
if target_status == FulfillmentStatus.SHIPPED and len(cleaned_tracking) < 3:
    raise InvalidOrderStateTransitionError(
        "A shipping tracking number (at least 3 characters) is required when shipping."
    )
```

The domain compares the requested step with the allowed successor. Shipping requires at least three trimmed tracking characters.

[backend/apps/orders/application/use_cases/order_lifecycle.py · L253–255](../../backend/apps/orders/application/use_cases/order_lifecycle.py#L253-L255)

```python
saved = self._order_repo.save_sub_order_fulfillment(transitioned)
if saved.fulfillment_status == FulfillmentStatus.DELIVERED:
    _credit_seller(self._payout_port, saved, release_at=now + RETURN_WINDOW)
```

Delivery records the sale through the payout port. The seller can withdraw it when the [return window](payouts.md) ends. The parent remains paid while shipments advance independently.

## Failure and recovery

Reload before retrying a stale transition. A second click can be invalid after the first succeeds. A delivered or lost item requires the [dispute workflow](disputes.md) for a refund.

## Reference

Transitions are enforced in the **domain layer** (pure Python). An invalid transition raises a domain error, which the shared exception handler turns into a `409` or `400` response.

## Parent order (`orders.status`)

Enum: `OrderStatusEnum` = `pending_payment | paid | cancelled | refunded`.

```mermaid
stateDiagram-v2
  [*] --> pending_payment: checkout
  pending_payment --> paid: payment succeeded
  pending_payment --> cancelled: buyer cancels / reservation expired
  paid --> refunded: full refund, or all sub-orders refunded/cancelled
```

## Seller sub-order (`seller_sub_orders.fulfillment_status`)

Enum: `FulfillmentStatusEnum` = `awaiting_payment | processing | packed | shipped | delivered | cancelled | refunded`.

```mermaid
stateDiagram-v2
  [*] --> awaiting_payment: checkout
  awaiting_payment --> processing: order paid
  awaiting_payment --> cancelled: buyer cancels store items (stock released)
  processing --> refunded: partial refund + restock
  processing --> packed: seller
  packed --> refunded: buyer cancels, 5 days late or shop suspended
  packed --> shipped: seller adds tracking
  shipped --> delivered: seller, or buyer confirms receipt
  shipped --> refunded: admin approves a lost parcel report
  delivered --> refunded: admin approves RMA dispute
```

Side effects:

| Transition | Side effect |
| :--- | :--- |
| `awaiting_payment → processing` | Inventory commits reservations, outbox notification `order.paid` |
| `processing` or `packed → refunded` (buyer partial cancel) | Restock, idempotent partial refund in `payments` |
| `awaiting_payment → cancelled` (buyer or expiry) | Stock, flash-sale quota and, when no discounted store remains, the coupon use are returned |
| `* → delivered` | `payouts` records `sale_credit` and `platform_fee` (5% of the products), on hold for 7 days or until the buyer confirms receipt |
| `shipped → refunded` (lost parcel) | Partial refund and outbox `dispute.resolved`. No restock and no clawback |
| `delivered → refunded` (RMA) | Restock, partial refund, `refund_clawback` ledger entry, outbox `dispute.resolved` |
| Every seller transition | Outbox notification `sub_order.fulfillment_updated` to the buyer |

## Stock reservation (`stock_reservations`)

```mermaid
stateDiagram-v2
  [*] --> active: checkout locks stock_items (sorted order)
  active --> committed: payment succeeded
  active --> released: cancel or expiry sweep
```

The reservation TTL is 15 minutes (`RESERVATION_TTL_MINUTES` in `place_order.py`). Celery Beat schedules `orders.expire_overdue_orders` every 60 seconds.

## Payment transaction (`payment_transactions.status`)

Enum: `PaymentStatusEnum` = `succeeded | failed | refunded`. With Stripe the buyer pays on [its page](payments.md#card-payments-with-stripe-test-mode). The mock provider lets the buyer simulate `succeed` or `fail`. For that buyer a completed retry using the same `idempotency_key` returns the existing transaction.

## RMA dispute (`dispute_tickets.status`)

```mermaid
stateDiagram-v2
  [*] --> open: buyer, shipment delivered or 14 days on its way
  open --> seller_responded: seller responds
  open --> approved_refund: admin approves
  open --> rejected: admin rejects
  seller_responded --> approved_refund: admin approves
  seller_responded --> rejected: admin rejects
```

A sub-order can have one open dispute at a time (a database constraint). A second one is only possible when a parcel reported as lost [arrives later](disputes.md).

## Payout request (`payout_requests.status`)

```mermaid
stateDiagram-v2
  [*] --> pending: seller requests (balance checked under row lock)
  pending --> paid: admin approves, payout_settlement written
  pending --> rejected: admin rejects
```

Ledger entry types: `sale_credit` (+), `platform_fee` (−), `payout_settlement` (−), `refund_clawback` (−). The available balance is the sum of entries minus money on hold and pending requests.

## Vendor store (`vendor_stores.status`)

Enum: `VendorStatusEnum` = `pending | approved | suspended`. Only `approved` stores can sell. Checkout ignores SKUs from stores that are not approved. A `suspended` store can still [finish its orders](vendor-approval.md).

## Product (`products.status`)

Enum: `ProductStatusEnum` = `draft | active | archived`. Only `active` products appear in the storefront.

## Flash sale item

A flash-sale item is active when `starts_at ≤ now < ends_at` and `sold_count < quota_limit`. While active, its `sale_price_satang` replaces the SKU price at cart and checkout. When the quota is exhausted, checkout returns `409 Conflict`. See [redis-and-celery.md](../infrastructure/redis-and-celery.md#flash-sale-quota-gate).

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Mock payment attempts](../concept/payments.md) · Next · [Unpaid order expiry](../concept/expiry.md)
