# Unread messages

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why does opening the bell change the unread total?

A message can already be in PostgreSQL while Mali sees an old count. The bell fetches an inbox snapshot on demand.

```mermaid
flowchart TD
    A["Open bell"] --> B["Request current feed"] --> C["Replace count and list"]
```

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L33–38](../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L33-L38)

```ts
async function toggleOpen(): Promise<void> {
  isOpen.value = !isOpen.value
  if (isOpen.value) {
    await refreshFeed()
  }
}
```

Opening the menu triggers a fresh read. The component also watches the signed-in user and loads on mount. It removes its document pointer listener before leaving.

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L40–50](../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L40-L50)

```ts
async function handleOpenItem(item: NotificationItem): Promise<void> {
  if (!item.isRead) {
    try {
      const { notificationRepository } = getContainer()
      await notificationRepository.markRead(item.id)
      unreadCount.value = Math.max(0, unreadCount.value - 1)
      items.value = items.value.map((n) => (n.id === item.id ? { ...n, isRead: true } : n))
    } catch {
      // ignore transient errors
    }
  }
```

Opening an unread entry calls the repository before decrementing the local count and updating the corresponding row. Mark all is a separate action.

## Failure and recovery

The component has no push subscription. If refresh fails, reopening can fetch the current state. The isolated browser smoke test checked payment confirmation after opening the menu. Read ownership is a separate API concern.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3`. Expect the suite to pass. Inspect the distinct checks for cursor continuation, rollback and schema equality.

Related · [REST API reference](../api/api-reference.md)

---

Previous · [Notification delivery](../concept/inbox.md) · Next · [Marketplace analytics](../concept/analytics.md)
