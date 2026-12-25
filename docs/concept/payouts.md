# Commission and payouts

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## How much can a shop withdraw from a 300 baht sale?

For a delivered net sale of 30,000 satang, the fee is 1,500, so the shop earns 28,500. It can withdraw that money 7 days after delivery, or right away when the buyer presses **I Received It**. One baht equals 100 satang.

The fee is taken from the products only. A [shipping fee](shipping.md) goes to the shop in full.

[![Marketplace escrow and 5 percent commission ledger flow](payout-escrow-flow.jpg)](payout-escrow-flow.jpg)

```mermaid
flowchart TD
    A["Delivered sale"] --> B["Signed ledger entries"] --> H["On hold, up to 7 days"] --> C["Pending withdrawal"] --> D["Admin settlement"]
```

[backend/apps/payouts/domain/entities.py · L28–32](../../backend/apps/payouts/domain/entities.py#L28-L32)

```python
def compute_platform_fee_satang(net_sale_satang: int) -> int:
    """Calculate 5% platform commission in exact integer satang."""
    if net_sale_satang <= 0:
        return 0
    return (net_sale_satang * PLATFORM_COMMISSION_BPS) // 10_000
```

The platform floors the fee in integer satang at 500 basis points. The ledger stores signed entries per store. It does not show a balancing second account for each entry.

[backend/apps/payouts/infrastructure/persistence/repositories.py · L205–213](../../backend/apps/payouts/infrastructure/persistence/repositories.py#L205-L213)

```python
self._lock_wallet(store_id)
*_, available = self._compute_balances(store_id)
if amount_satang <= 0:
    raise ValidationDomainError("Payout amount must be positive.")
if amount_satang > available:
    raise ConflictDomainError(
        f"Requested payout ({amount_satang} satang) exceeds available balance "
        f"({available} satang)."
    )
```

A request takes the store’s [wallet lock](concurrency.md) and subtracts pending amounts and money on hold from the signed balance. Available funds are floored at zero. Approval posts a settlement debit and rejection frees the pending amount.

## Why is some money on hold?

A buyer can report a problem for 7 days after delivery. If the shop had already withdrawn the money, a refund would leave its wallet below zero and the marketplace would pay.

[backend/apps/payouts/infrastructure/persistence/repositories.py · L121–127](../../backend/apps/payouts/infrastructure/persistence/repositories.py#L121-L127)

```python
held_sales = EarningsHoldModel.objects.filter(store_id=store_id).filter(
    models.Q(is_disputed=True) | models.Q(release_at__gt=datetime.now(UTC))
)
agg = PayoutLedgerEntryModel.objects.filter(
    store_id=store_id, sub_order_id__in=held_sales.values("sub_order_id")
).aggregate(net=models.Sum("signed_amount_satang"))
return max(0, int(agg["net"] or 0))
```

Each delivered sale has a row in `payout_earnings_holds` with its release date. No job is needed to release it: the date simply passes. An open [dispute](disputes.md) keeps the money on hold until an admin decides, however long that takes. Sales from before this rule have no row, so they were never put on hold.

## Failure and recovery

A later return can lower earnings after a seller submits a withdrawal request. Approval re-acquires the store's [wallet lock](concurrency.md) and checks the current net ledger (`_compute_net_ledger`) minus money on hold before posting the settlement debit: if a refund clawback reduced earnings below the requested amount, approval raises `409 Conflict` so the admin rejects the stale request instead of overdrawing the wallet. Paid represents internal settlement only. Verify the ledger before relying on it for external disbursement.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5 tests/wave7/test_payout_approval.py tests/wave8/test_payout_hold.py`. Expect all to pass, including the check that a refund clawback blocks approval of a stale withdrawal request.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Returns and disputes](../concept/disputes.md) · Next · [Notification delivery](../concept/inbox.md)
