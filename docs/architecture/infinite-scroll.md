# Infinite scroll

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Why is there still a Load More button?

The catalog watches a marker near the bottom of the list. An intersection observer reports when the marker enters view. Manual loading remains useful when observation is unavailable.

```mermaid
flowchart TD
    A["Marker visible"] --> B["Guard current request"] --> C["Append next slice"]
```

[frontend/src/features/catalog/presentation/composables/useIntersectionObserver.ts · L20–35](../../frontend/src/features/catalog/presentation/composables/useIntersectionObserver.ts#L20-L35)

```ts
watch(
  targetRef,
  (el) => {
    disconnect()
    if (!el || typeof IntersectionObserver === 'undefined') return
    observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        onIntersect()
      }
    }, options)
    observer.observe(el)
  },
  { immediate: true },
)

onBeforeUnmount(disconnect)
```

The composable disconnects the previous target, skips unsupported browsers and releases the observer before unmount. It does not cancel an already issued request.

[frontend/src/features/catalog/presentation/pages/ProductListPage.vue · L218–228](../../frontend/src/features/catalog/presentation/pages/ProductListPage.vue#L218-L228)

```ts
async function loadMoreCursor(): Promise<void> {
  if (
    paginationMode.value !== 'cursor' ||
    !hasMoreCursor.value ||
    !nextCursor.value ||
    isLoadingMoreCursor.value ||
    isLoading.value
  ) {
    return
  }
  isLoadingMoreCursor.value = true
```

The page checks the mode, loading flags and cursor before fetching. Returned rows append to the displayed list. Cards use product IDs as keys.

## Failure and recovery

This is cumulative rendering. Long sessions retain older cards. Change filters during a slow fetch and watch for stale appended results. In a seeded browser compare the button with scrolling.

## How to check

From `frontend/`, run `npm run test:unit -- ProductListPage`. Expect the selected component or composable tests to pass.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Pages and cursor loading](../concept/pagination.md) · Next · [Product images](../concept/images.md)
