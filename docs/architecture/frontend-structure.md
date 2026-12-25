# Frontend structure

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## How does the browser decide which portal to open?

A seller follows a bookmark to the dashboard. Vue mounts the app and the router waits for account state before choosing a screen.

[frontend/src/main.ts · L12–17](../../frontend/src/main.ts#L12-L17)

```ts
const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(createAppRouter())
app.mount('#app')
```

Pinia provides shared state before navigation begins. A route can load a feature only when visited.

[frontend/src/core/router/guards.ts · L27–33](../../frontend/src/core/router/guards.ts#L27-L33)

```ts
if (!authStore.isInitialized) {
  await authStore.initializeSession()
}

if (to.meta.guestOnly && authStore.isAuthenticated) {
  return { path: '/', replace: true }
}
```

Session restoration runs before the guest-only decision. The guard also checks required roles on restricted routes.

## Failure and recovery

An old bookmark can redirect home during history navigation. A route alone cannot grant API permissions. Check the response as well as the URL.

## Reference

Stack: Vue 3.5 (`<script setup lang="ts">`), TypeScript 5.8, Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), Pinia 3, Vue Router 4, Vitest, Playwright, `openapi-typescript`.

Runtime dependencies are only `vue`, `vue-router`, and `pinia`. HTTP uses the native `fetch` API.

## Top-level layout

```text
frontend/
├── src/
│   ├── assets/main.css          # Anodized Studio design tokens (@theme) + dark mode
│   ├── core/                    # Cross-feature infrastructure
│   │   ├── api/openapi.generated.ts  # Types generated from backend/openapi.yaml
│   │   ├── design-system/       # BaseButton, BaseCard, BaseInput, BaseSelect, BaseModal, BaseBadge, BaseSkeleton, ...
│   │   ├── di/container.ts      # Composition root (repositories + use cases)
│   │   ├── error/app-error.ts   # Normalized API error
│   │   ├── format/money.ts      # formatSatangToThb()
│   │   ├── http/                # HttpClient (JWT + single-flight refresh), TokenStorage
│   │   ├── layouts/             # StorefrontLayout, SellerDashboardLayout, AdminLayout, DevQuickSwitchBar
│   │   ├── router/              # Routes + role guards
│   │   └── theme/useTheme.ts    # Light/dark toggle
│   └── features/                # One folder per feature
│       ├── auth/ catalog/ cart/ orders/ payouts/ reviews/
│       ├── inventory/ notifications/ vendors/
│       └── seller/ admin/ storefront/   # Portal pages composing other features
├── scripts/check-architecture.mjs
├── e2e/marketplace.spec.ts      # Playwright end-to-end test
└── vite.config.ts
```

## Inside one feature

```text
features/catalog/
├── domain/
│   ├── entities/catalog.ts            # ProductSummary, ProductDetail, FlashSaleItem, ...
│   ├── repositories/catalog-repository.ts
│   └── use-cases/catalog.use-cases.ts
├── data/
│   ├── dto/catalog.dto.ts             # snake_case wire types
│   ├── mappers/catalog.mapper.ts      # DTO → entity
│   ├── datasources/catalog-api.datasource.ts
│   └── repositories/catalog.repository.impl.ts
└── presentation/
    ├── pages/        ProductListPage.vue, ProductDetailPage.vue, WishlistPage.vue
    ├── components/   ProductCard.vue, SkuVariantPicker.vue, FlashSaleStrip.vue
    ├── composables/  useDebounce.ts, useIntersectionObserver.ts, useCountdown.ts
    └── stores/       wishlist.store.ts
```

## Data flow

[Open the Vue data flow](frontend-architecture.svg)

```mermaid
flowchart TD
  Page["Page / Component"] -->|dependency injection| Repo["Repository interface"]
  Repo -.implemented by.-> Impl["RepositoryImpl"]
  Impl --> DS["ApiDataSource"]
  DS --> HTTP["HttpClient (fetch + JWT)"]
  HTTP --> API["/api/v1 (Vite proxy → Django)"]
  Impl --> Mapper["DTO → Entity mapper"]
```

## Dependency injection

`src/core/di/container.ts` builds every repository and use case once and exposes them through `getContainer()`. Tests call `setContainerForTests()` to inject fakes, for example `ProductListPage.spec.ts` uses a controlled catalog repository to test race conditions in live search.

## HTTP client

`src/core/http/http-client.ts`:

- Adds `Authorization: Bearer <access>` unless `skipAuth` is set.
- On an eligible 401 within one client instance, performs **one shared refresh** (`POST /auth/refresh/`) even if many requests fail at once, then retries the original request.
- Converts the backend error envelope into `AppError`.

## Routing and guards

| Path | Layout | Access |
| :--- | :--- | :--- |
| `/`, `/products/:slug`, `/stores/:slug` | Storefront | Public |
| `/cart` | Storefront | Public (guest cart) |
| `/checkout`, `/orders`, `/orders/:id`, `/wishlist`, `/seller/apply` | Storefront | Signed in |
| `/auth/login`, `/auth/register` | Storefront | Guests only |
| `/seller` | Seller dashboard | `seller` |
| `/admin` | Admin | `staff`, `admin` |
| `/forbidden` | Storefront | Shown on role mismatch |

`src/core/router/guards.ts` reads `meta.requiresAuth`, `meta.guestOnly`, and `meta.roles`. Unauthenticated users are redirected to login with `?redirect=`; direct role mismatches go to `/forbidden`.

## Design system — Anodized Studio

Defined in `src/assets/main.css` with Tailwind v4 `@theme` semantic tokens (`ink-*`, `surface-*`, `line-*`, `brand-*`, `status-*`).

| Item | Value |
| :--- | :--- |
| Brand | Signal Orange (`--color-brand-600: #ea580c`) |
| Dark surfaces | Anodized Carbon (`#111317` / `#181B22`) via `html[data-theme="dark"]` |
| Sans font | Plus Jakarta Sans + IBM Plex Sans Thai |
| Mono font | JetBrains Mono (prices, codes) |

Shared components use semantic tokens, so light and dark modes switch without changing component code.

## Loading skeletons

While data is on its way, a page shows grey shapes in the layout of the real content, so little moves when the answer arrives.

| Piece | Use |
| :--- | :--- |
| `BaseSkeleton` | One grey shape. The caller sets the size: `class="h-4 w-1/2"` |
| `SkeletonRegion` | Goes around the shapes. Its `label` is read out by screen readers, which skip the shapes |
| `SkeletonRows`, `SkeletonStatCards` | A list, and the four number cards of the seller and admin pages |
| `AppStartSkeleton` | Shown by `App.vue` until the router has opened the first page |

A page skeleton lives in the feature it belongs to, for example `ProductGridSkeleton.vue` in `catalog`. Start with `isLoading = ref(true)`: with `false`, the page shows its "nothing here" text for a moment before the request starts. The shapes stop pulsing for people who asked their system for less motion.

## Dev quick switch

`DevQuickSwitchBar.vue` (development only) signs in as Guest, Buyer 1, Seller 1, or Admin with one click, using the seeded demo accounts.

## How to check

From `frontend/`, run `npm run test:unit -- guards`. Expect the selected component or composable tests to pass.

Related · [Route loading and guards](../architecture/navigation.md)

---

Previous · [Cross-module communication](../architecture/cross-module-communication.md) · Next · [Route loading and guards](../architecture/navigation.md)
