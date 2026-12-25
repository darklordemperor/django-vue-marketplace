# Store approval and ownership

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Can a newly registered shop ship another store’s order?

Dao applies for a shop. The account role opens a portal, while an approved store identifier determines which records Dao can change.

```mermaid
flowchart TD
    A["Application"] --> B["Admin approval"] --> C["Seller role"] --> D["Store ownership check"]
```

[backend/apps/vendors/application/use_cases/review_vendor_store.py · L28–36](../../backend/apps/vendors/application/use_cases/review_vendor_store.py#L28-L36)

```python
store = self._vendor_repo.get_for_update(cmd.store_id)
if store is None:
    raise VendorStoreNotFoundError()

if cmd.action == VendorReviewAction.APPROVE:
    updated = self._vendor_repo.save_status(store.approve())
    self._account_role_port.promote_to_seller(updated.owner_user_id)
else:
    updated = self._vendor_repo.save_status(store.suspend(cmd.reason))
```

Review locks the store. Approval promotes the owner, while suspension follows a separate branch. Reload account details after a role change.

[backend/apps/orders/domain/entities.py · L223–226](../../backend/apps/orders/domain/entities.py#L223-L226)

```python
def ensure_owned_by(self, store_id: UUID) -> None:
    """Enforce seller tenant isolation (cross-tenant probes surface as 404)."""
    if self.store_id != store_id:
        raise SubOrderNotFoundError()
```

A shipment checks the store identifier even for a seller. Hiding another store’s record behind a missing-record error limits disclosure.

## What happens to open orders when a shop is suspended?

The shop disappears from the store and can’t sell or withdraw. Its buyers have already paid, so it must still finish their orders.

| A suspended shop can | It can’t |
| --- | --- |
| See, pack and ship its orders | Sell, or add and edit products |
| Answer disputes | Change its details |
| See its wallet and statistics | Withdraw money |

A buyer who doesn’t want to wait can [cancel](refunds.md) a shipment until it is shipped, even if it is already packed.

## Failure and recovery

A stale navigation menu can disagree with the API. Staff can read selected admin lists, while approval needs a platform admin. Check store status before escalating.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase2 tests/wave8/test_order_problems.py`. Expect the suite to pass. Check the approval and cross-store denial assertions.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Sign-in and token renewal](../concept/session.md) · Next · [Search and suggestions](../concept/search.md)
