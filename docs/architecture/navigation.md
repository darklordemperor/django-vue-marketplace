# Route loading and guards

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Why does a portal bookmark sometimes open the home page?

Opening a bookmark in a new tab starts a fresh Vue application. Vue Router chooses a layout, resolves a child page and checks whether the account is allowed there.

```mermaid
flowchart TD
    A["URL"] --> B["Matched layout"] --> C["Guard decision"] --> D["Lazy page"]
```

[frontend/src/core/router/index.ts · L7–16](../../frontend/src/core/router/index.ts#L7-L16)

```ts
export const appRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    component: StorefrontLayout,
    children: [
      {
        path: '',
        name: 'storefront-home',
        component: () => import('@/features/catalog/presentation/pages/ProductListPage.vue'),
      },
```

The root path renders ProductListPage inside StorefrontLayout. Static layout imports load up front. Dynamic imports allow Vite to split pages into separate chunks.

[frontend/src/core/router/guards.ts · L46–57](../../frontend/src/core/router/guards.ts#L46-L57)

```ts
if (requiredRoles && requiredRoles.length > 0 && !authStore.hasRole(requiredRoles)) {
  // If user pressed Browser Back/Forward onto a portal from an earlier role session,
  // land them cleanly on Storefront Home instead of trapping Back history on 403.
  if (isHistoryPop) {
    return { path: '/', replace: true }
  }
  return {
    path: '/forbidden',
    query: { attempted: to.path },
    replace: true,
  }
}
```

A role mismatch during browser history navigation goes home. A direct mismatch leads to the forbidden page. Server permissions still apply after a successful route change.

## Failure and recovery

A stale browser tab may fail to retrieve a chunk. Check the asset request before diagnosing a role problem. No dedicated chunk retry policy was found.

## How to check

From `frontend/`, run `npm run test:unit -- guards`. Expect the selected component or composable tests to pass.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Frontend structure](../architecture/frontend-structure.md) · Next · [Display and accessibility](../architecture/display.md)
