# Commission and payouts

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## How much can a shop withdraw from a 300 baht sale?

For a delivered net sale of 30,000 satang, the fee is 1,500. With no other entries or pending requests the shop can request 28,500. One baht equals 100 satang.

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

[backend/apps/payouts/infrastructure/persistence/repositories.py · L144–152](../../backend/apps/payouts/infrastructure/persistence/repositories.py#L144-L152)

```python
list(PayoutLedgerEntryModel.objects.select_for_update().filter(store_id=store_id))
_, _, _, _, _, available = self._compute_balances(store_id)
if amount_satang <= 0:
    raise ValidationDomainError("Payout amount must be positive.")
if amount_satang > available:
    raise ConflictDomainError(
        f"Requested payout ({amount_satang} satang) exceeds available balance "
        f"({available} satang)."
    )
```

A request locks existing ledger rows and subtracts pending amounts from the signed balance. Available funds are floored at zero. Approval posts a settlement debit and rejection frees the pending amount.

## Failure and recovery

A later return can lower earnings. Review locks the request and checks pending status. No fresh balance check is evident at approval. Paid represents internal settlement only. Verify the ledger before relying on it for external disbursement.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5`. Expect the suite to pass. Inspect the task-specific assertions for imports, commissions, disputes and sale limits.

Related · [Seller CSV imports](../concept/csv-import.md)

---

Previous · [Returns and disputes](../concept/disputes.md) · Next · [Notification delivery](../concept/inbox.md)
