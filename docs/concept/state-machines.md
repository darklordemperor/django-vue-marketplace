# Lifecycles and State Machines

[← Docs index](../README.md) · Previous: [domain-overview.md](domain-overview.md)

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
  processing --> cancelled: buyer cancels before packing
  processing --> refunded: partial refund + restock
  processing --> packed: seller
  packed --> shipped: seller adds tracking
  shipped --> delivered: seller
  delivered --> refunded: admin approves RMA dispute
```

Side effects:

| Transition | Side effect |
| :--- | :--- |
| `awaiting_payment → processing` | Inventory commits reservations, outbox notification `order.paid` |
| `processing → refunded` (buyer partial cancel) | Restock, idempotent partial refund in `payments` |
| `* → delivered` | `payouts` records `sale_credit` and `platform_fee` (5%) |
| `delivered → refunded` (RMA) | Restock, partial refund, `refund_clawback` ledger entry, outbox `dispute.resolved` |
| Every seller transition | Outbox notification `sub_order.fulfillment_updated` to the buyer |

## Stock reservation (`stock_reservations`)

```mermaid
stateDiagram-v2
  [*] --> reserved: checkout locks stock_items (sorted order)
  reserved --> committed: payment succeeded
  reserved --> released: cancel or expiry sweep
```

The reservation TTL is 15 minutes (`RESERVATION_TTL_MINUTES` in `place_order.py`). Celery Beat runs `orders.expire_overdue_orders` every 60 seconds.

## Payment transaction (`payment_transactions.status`)

Enum: `PaymentStatusEnum` = `succeeded | failed | refunded`. The mock provider lets the buyer simulate `succeed` or `fail`. The same `idempotency_key` returns the existing transaction.

## RMA dispute (`dispute_tickets.status`)

```mermaid
stateDiagram-v2
  [*] --> open: buyer, shipment must be delivered
  open --> seller_responded: seller responds
  open --> approved_refund: admin approves
  open --> rejected: admin rejects
  seller_responded --> approved_refund: admin approves
  seller_responded --> rejected: admin rejects
```

Only one dispute is allowed per sub-order (one-to-one constraint).

## Payout request (`payout_requests.status`)

```mermaid
stateDiagram-v2
  [*] --> pending: seller requests (balance checked under row lock)
  pending --> paid: admin approves, payout_debit written
  pending --> rejected: admin rejects
```

Ledger entry types: `sale_credit` (+), `platform_fee` (−), `payout_debit` (−), `refund_clawback` (−). The available balance is the sum of entries minus pending requests.

## Vendor store (`vendor_stores.status`)

Enum: `VendorStatusEnum` = `pending | approved | suspended`. Only `approved` stores can sell. Checkout ignores SKUs from stores that are not approved.

## Product (`products.status`)

Enum: `ProductStatusEnum` = `draft | active | archived`. Only `active` products appear in the storefront.

## Flash sale item

A flash-sale item is active when `starts_at ≤ now < ends_at` and `sold_count < quota_limit`. While active, its `sale_price_satang` replaces the SKU price at cart and checkout. When the quota is exhausted, checkout returns `409 Conflict`. See [redis-and-celery.md](../infrastructure/redis-and-celery.md#flash-sale-quota-gate).
