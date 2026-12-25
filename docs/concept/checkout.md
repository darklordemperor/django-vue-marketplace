# Atomic checkout

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Can a failed order empty the cart?

Mali submits two items and the last one sells out. A unit of work groups database changes so an exception can roll back earlier reservations along with the order.

```mermaid
flowchart TD
    A["Lock and read cart"] --> B["Reserve stock"] --> C["Save split order"] --> D["Clear cart"]
```

[backend/shared_kernel/infrastructure/unit_of_work.py · L16–19](../../backend/shared_kernel/infrastructure/unit_of_work.py#L16-L19)

```python
def __enter__(self) -> DjangoUnitOfWork:
    self._atomic = transaction.atomic()
    self._atomic.__enter__()
    return self
```

The Django adapter opens an atomic block. The use case runs its database calls on that boundary and passes exceptions back through the adapter on exit.

[backend/apps/orders/application/use_cases/place_order.py · L169–182](../../backend/apps/orders/application/use_cases/place_order.py#L169-L182)

```python
created_order = self._order_repo.create_split_order(
    order_id=order_id,
    order_number=order_number,
    buyer_user_id=cmd.buyer_user_id,
    total_satang=total_satang,
    coupon_code=applied_code,
    discount_satang=total_discount,
    currency="THB",
    shipping_address=address,
    idempotency_key=cleaned_key,
    reservation_expires_at=expires_at,
    sub_orders=sub_specs,
)
self._cart_port.clear_cart(cmd.buyer_user_id)
```

Only after pricing, reservations and coupon validation does checkout write the split and clear the cart. Each line preserves the selected attributes and price, and each shipment its [shipping fee](shipping.md).

## Failure and recovery

A rollback leaves prior database state intact. Separate address writes and Redis increments are outside that guarantee. After a lost response, inspect order history before submitting again.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Shop details and shipping fees](shipping.md) · Next · [Duplicate checkout requests](../concept/retries.md)
