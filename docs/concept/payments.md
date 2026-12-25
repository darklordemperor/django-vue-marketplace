# Mock payment attempts

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why is a failed payment still in history?

Mali chooses the simulated failure. The platform saves an attempt and keeps the order pending. No external provider or bank is contacted in this default mode. For real card pages see [Stripe test mode](#card-payments-with-stripe-test-mode).

```mermaid
flowchart TD
    A["Check payment key"] --> B["Read buyer order"] --> C["Simulate outcome"] --> D["Record transaction"]
```

[backend/apps/payments/application/use_cases/payment_operations.py · L54–61](../../backend/apps/payments/application/use_cases/payment_operations.py#L54-L61)

```python
existing = self._payment_repo.get_by_idempotency_key(cleaned_key)
if existing is not None:
    if (
        existing.order_id != cmd.order_id
        or existing.buyer_user_id != cmd.buyer_user_id
    ):
        raise DuplicatePaymentIdempotencyMismatchError()
    return PaymentTransactionResult.from_entity(existing)
```

The payment key lookup checks order and buyer. Replaying a failed attempt returns that failure. The detail screen generates a fresh key per payment action.

[backend/apps/payments/application/use_cases/payment_operations.py · L84–97](../../backend/apps/payments/application/use_cases/payment_operations.py#L84-L97)

```python
    succeeded_tx = self._payment_repo.create_transaction(
        order_id=order_snap.order_id,
        buyer_user_id=cmd.buyer_user_id,
        amount_satang=order_snap.total_satang,
        currency=order_snap.currency,
        provider="mock_gateway",
        provider_reference=ref_code,
        idempotency_key=cleaned_key,
        status=PaymentStatus.SUCCEEDED,
        failure_reason="",
    )
    self._order_port.mark_order_paid(order_id=order_snap.order_id)

return PaymentTransactionResult.from_entity(succeeded_tx)
```

On success the payment use case asks orders to mark the purchase paid. Orders commits stock and updates shipments inside the database transaction.

## Failure and recovery

A fresh attempt needs a payable order. A lost response may hide success. Reload the order and payment history before trying another action. 
## Card payments with Stripe test mode

Set `PAYMENT_PROVIDER=stripe` with your own test keys and the simulated endpoint is switched off.

```mermaid
sequenceDiagram
  participant B as Buyer
  participant A as Django
  participant S as Stripe
  B->>A: Pay by Card
  A->>S: Create the payment page
  B->>S: Pays there
  par Whichever is first
    S->>A: Signed webhook
  and
    B->>A: Returns and confirms
  end
  A->>A: Lock order, record payment once
```

- Card details never reach this project.
- Clicking pay twice opens the same page. The webhook and the return can both arrive, and the payment is still recorded once.
- If the money arrives after the order was closed, was already paid or changed its total, the payment is recorded as failed and the money is sent back automatically.
- A refund is saved in the same transaction as the order change. A worker sends it and retries for up to 23 hours. After that it is marked failed and listed in Django admin for a person to handle.
- The tests use a [local stand-in](../../backend/tests/wave6/fake_stripe.py) for Stripe. It has not been run against the real service.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Flash sale quotas](../concept/flash-sales.md) · Next · [Order and shipment states](../concept/state-machines.md)
