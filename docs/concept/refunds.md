# Cancellation and refunds

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Can Mali cancel just the shoes?

A shipment is one store’s share. Before payment there is stock to release. After payment the same request may require a new financial record.

```mermaid
flowchart TD
    A["Select shipment"] --> B["Check stage"] --> C["Release hold or refund paid lines"]
```

[backend/apps/orders/application/use_cases/order_lifecycle.py · L432–441](../../backend/apps/orders/application/use_cases/order_lifecycle.py#L432-L441)

```python
target_sub = order.get_sub_order(sub_order_id)
suspended = self._vendor_port.get_suspended_store_ids({target_sub.store_id})
if not target_sub.can_buyer_cancel(
    now=datetime.now(UTC), store_suspended=bool(suspended)
):
    raise InvalidOrderStateTransitionError(
        f"Cannot cancel shipment in status '{target_sub.fulfillment_status.value}'."
    )

other_subs = [s for s in order.sub_orders if s.id != sub_order_id]
```

Awaiting payment and processing always qualify. A packed shipment qualifies when the shop is [suspended](vendor-approval.md) or hasn’t shipped within 5 days of the order. The unpaid branch releases selected SKUs and recalculates the remaining payable total.

[backend/apps/orders/application/use_cases/order_lifecycle.py · L487–505](../../backend/apps/orders/application/use_cases/order_lifecycle.py#L487-L505)

```python
self._payment_refund_port.issue_partial_refund(
    order_id=order.id,
    sub_order_id=target_sub.id,
    buyer_user_id=buyer_user_id,
    amount_satang=target_sub.paid_satang,
    currency=order.currency,
)
all_terminated = all(
    s.fulfillment_status
    in {FulfillmentStatus.CANCELLED, FulfillmentStatus.REFUNDED}
    for s in other_subs
)
next_parent_status = OrderStatus.REFUNDED if all_terminated else OrderStatus.PAID
updated = self._order_repo.update_single_sub_order_and_parent(
    order_id=order.id,
    sub_order_id=target_sub.id,
    sub_order_status=FulfillmentStatus.REFUNDED,
    parent_order_status=next_parent_status,
)
```

The paid branch restocks, requests a partial refund and checks whether all other shipments are terminal. A full payment refund follows a separate path.

## Failure and recovery

The refund is what the buyer paid that shop, shipping included. A packed parcel that is on time can’t be cancelled on its own. A full refund of the order stays possible until something ships. Paying or refunding the whole order later only touches shipments that are still open, so a cancelled one stays cancelled and its stock is not returned twice. A full refund pays back only what is left after earlier partial refunds.

Once any shipment has shipped, a full refund is refused with 409. The buyer opens a [dispute](disputes.md) instead, after delivery or when the parcel seems lost. With card payments the refund is saved with the order change and sent by a [worker](payments.md#card-payments-with-stripe-test-mode).

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave2 tests/wave6/test_refunds_after_partial_cancel.py tests/wave8/test_order_problems.py`. Expect the suite to pass. Follow the two-store example through addresses, coupons, a partial cancellation and review eligibility.

Related · [Saved addresses](../concept/addresses.md)

---

Previous · [Unpaid order expiry](../concept/expiry.md) · Next · [Verified purchase reviews](../concept/reviews.md)
