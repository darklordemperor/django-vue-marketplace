# Notification delivery

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Can the order be paid before the message appears?

A payment records an outbox event, a stored instruction for creating an inbox entry. This separates the business transaction from the buyer’s message.

```mermaid
flowchart TD
    A["Save event"] --> B["Database commit"] --> C["Worker task"] --> D["Inbox row"]
```

[backend/apps/notifications/infrastructure/tasks.py · L73–78](../../backend/apps/notifications/infrastructure/tasks.py#L73-L78)

```python
def dispatch_after_commit(self, event_id: UUID) -> None:
    # If this step is lost, redeliver_outbox_events_task finds the saved event
    transaction.on_commit(
        lambda: enqueue_or_leave_for_sweeper(process_outbox_event_task, str(event_id)),
        robust=True,
    )
```

The dispatcher registers a callback on the transaction. Rollback discards it. After commit it hands the event to a Celery worker. Local settings and tests run that task in the same process.

[backend/apps/notifications/application/use_cases.py · L112–121](../../backend/apps/notifications/application/use_cases.py#L112-L121)

```python
def execute(self, event_id: UUID) -> bool:
    with self._uow:
        event = self._repo.get_outbox_for_update(event_id)
        if event is None or event.status == OutboxStatus.PROCESSED:
            return False
        payload = event.payload
        recipient_raw = str(payload.get("recipient_user_id", ""))
        if not recipient_raw:
            self._repo.mark_outbox_failed(event.id)
            return False
```

The processor locks the event, skips processed entries and marks a missing recipient as failed. It creates the notification and marks the event processed together. When the event payload sets `send_email=True` (for payment, shipment, and dispute outcomes), it also saves a [notification email](order-emails.md) row and queues SMTP delivery after commit.

## Failure and recovery

If the process stops or Redis is down right after commit, the saved event stays pending. A sweep every minute delivers it, with at most five attempts. There is no push stream. Reopen the feed and compare order state before repeating a purchase.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3`. Expect the suite to pass. Inspect the distinct checks for cursor continuation, rollback and schema equality.

Related · [Order notification emails](order-emails.md) · [REST API reference](../api/api-reference.md)

---

Previous · [Commission and payouts](payouts.md) · Next · [Order notification emails](order-emails.md)
