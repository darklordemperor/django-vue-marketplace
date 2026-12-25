# Unread messages

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why does opening the bell change the unread total?

A message can already be in PostgreSQL while Mali sees an old count. The bell fetches an inbox snapshot when it is opened and whenever the server says there is news.

```mermaid
flowchart TD
    A["Open bell"] --> B["Request current feed"] --> C["Replace count and list"]
    D["Server: something changed"] --> B
```

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L51–57](../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L51-L57)

```ts
async function toggleOpen(): Promise<void> {
  isOpen.value = !isOpen.value
  toast.value = null
  if (isOpen.value) {
    await refreshFeed()
  }
}
```

Opening the menu triggers a fresh read. The component also watches the signed-in user and loads on mount. It removes its document pointer listener before leaving.

[frontend/src/features/notifications/presentation/components/NotificationBell.vue · L59–69](../../frontend/src/features/notifications/presentation/components/NotificationBell.vue#L59-L69)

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

## How does a new message appear without reloading the page?

The browser keeps one request open to `/notifications/stream/`, and the server writes a line into it when there is news. This is called *server-sent events*. The worker that saves a notification may run on another machine than the open request, so Redis passes the news between them.

```mermaid
sequenceDiagram
    participant W as worker
    participant R as Redis
    participant L as live service
    participant B as browser
    B->>L: GET /notifications/stream/ (stays open)
    W->>W: save the notification
    W->>R: publish "changed" for this user
    R->>L: changed
    L->>B: data: changed
    B->>B: load the feed, show a pop-up
```

[backend/apps/notifications/infrastructure/live_updates.py · L107–120](../../backend/apps/notifications/infrastructure/live_updates.py#L107-L120)

```python
async with hub.listen(user_id) as news:
    while (seconds_left := until - time.time()) > 0:
        try:
            async with asyncio.timeout(min(HEARTBEAT_SECONDS, seconds_left)):
                await news.wait()
        except TimeoutError:
            if not hub.is_connected:
                return
            yield b": still here\n\n"  # finds out about browsers that are gone
            continue
        if not hub.is_connected:
            return
        news.clear()
        yield b"data: changed\n\n"
```

Only the word “changed” travels this way. The message itself always comes from PostgreSQL, so a lost signal is never a lost notification.

An open request would block a thread of the normal web server, and there are only 8. In production the `live` service holds them instead. It runs the same code on an async server, where one process can wait for many browsers. 300 open streams on a laptop used about 150 MB, and the shop still answered in 21 ms.

## Failure and recovery

The stream ends when the access token expires, and the browser connects again with a new one. Where the server can’t push (local development, or `live` or Redis is down), the browser asks every 30 seconds instead. A hidden tab disconnects and catches up when it is shown again. If refresh fails, reopening can fetch the current state. The isolated browser smoke test checked payment confirmation after opening the menu. Read ownership is a separate API concern.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3 tests/wave7/test_live_notifications.py`. Expect the suite to pass.

Related · [REST API reference](../api/api-reference.md)

---

Previous · [Order notification emails](order-emails.md) · Next · [Marketplace analytics](analytics.md)
