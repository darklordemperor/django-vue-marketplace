# Commission and payouts

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## How much can a shop withdraw from a 300 baht sale?

For a delivered net sale of 30,000 satang, the fee is 1,500. With no other entries or pending requests the shop can request 28,500. One baht equals 100 satang.

[![Marketplace escrow and 5 percent commission ledger flow](payout-escrow-flow.jpg)](payout-escrow-flow.jpg)

```mermaid
flowchart TD
    A["Delivered sale"] --> B["Signed ledger entries"] --> C["Pending withdrawal"] --> D["Admin settlement"]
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

[backend/apps/payouts/infrastructure/persistence/repositories.py · L163–171](../../backend/apps/payouts/infrastructure/persistence/repositories.py#L163-L171)

```python
self._lock_wallet(store_id)
_, _, _, _, _, available = self._compute_balances(store_id)
if amount_satang <= 0:
    raise ValidationDomainError("Payout amount must be positive.")
if amount_satang > available:
    raise ConflictDomainError(
        f"Requested payout ({amount_satang} satang) exceeds available balance "
        f"({available} satang)."
    )
```

A request takes the store’s [wallet lock](concurrency.md) and subtracts pending amounts from the signed balance. Available funds are floored at zero. Approval posts a settlement debit and rejection frees the pending amount.

## Failure and recovery

A later return can lower earnings after a seller submits a withdrawal request. Approval re-acquires the store's [wallet lock](concurrency.md) and checks the current net ledger (`_compute_net_ledger`) before posting the settlement debit: if a refund clawback reduced earnings below the requested amount, approval raises `409 Conflict` so the admin rejects the stale request instead of overdrawing the wallet. Paid represents internal settlement only. Verify the ledger before relying on it for external disbursement.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5 tests/wave7/test_payout_approval.py`. Expect both suites to pass, including the check that a refund clawback blocks approval of a stale withdrawal request.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Returns and disputes](../concept/disputes.md) · Next · [Notification delivery](../concept/inbox.md)
