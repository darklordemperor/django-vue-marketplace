# Admin history

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Who approved this payout?

Admins approve stores, payouts and refunds, and create coupons and sales. Each of these actions adds a line to the history: who, when, what, the amount and the note. Admins see it at the bottom of the admin page.

```mermaid
flowchart TD
    A["Admin approves a payout"] --> B["One transaction"]
    B --> C["Payout is approved"]
    B --> D["History line is added"]
```

[backend/apps/audit/application/use_cases.py · L30–33](../../backend/apps/audit/application/use_cases.py#L30-L33)

```python
with self._uow:
    result = run()
    self._repo.add(actor, action, describe(result))
return result
```

Both are saved, or neither is. So there is no action without a line, and no line for an action that failed. The admin’s email is copied into the line, so it stays readable if the account changes later.

## Can someone change the history?

Not through the app. PostgreSQL itself refuses it with a *trigger*, a function that runs before each update or delete:

[backend/apps/audit/migrations/0002_append_only.py · L11–18](../../backend/apps/audit/migrations/0002_append_only.py#L11-L18)

```sql
CREATE FUNCTION audit_entries_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_entries can only be added to, not changed or deleted';
END
$$;
CREATE TRIGGER audit_entries_append_only
    BEFORE UPDATE OR DELETE ON audit_entries
    FOR EACH ROW EXECUTE FUNCTION audit_entries_append_only();
```

This stops mistakes and someone who gets into the app. It doesn’t stop a person with full control over the database, who can remove the trigger.

## Failure and recovery

Actions in Django admin (`/admin/`) are not in this history. Django keeps its own log for those. If a line can’t be saved, the action is undone too and the admin can try again.

When you add an admin endpoint that changes something, wrap it in `run_audited`. A test fails if you forget.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave7/test_audit.py`. Expect the suite to pass.

Related · [Store approval and ownership](vendor-approval.md) · [Commission and payouts](payouts.md)

---

Previous · [Marketplace analytics](analytics.md) · Next · [Local infrastructure](../infrastructure/infra-overview.md)
