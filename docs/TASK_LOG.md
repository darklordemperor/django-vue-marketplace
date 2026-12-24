# Engineering Task Log — `django-vue-marketplace`

> **Standing Rule**: Every completed phase, bug fix, or numbered task in this repository is logged here with its architecture decisions, database migrations, API endpoints, frontend components, and real verification results.

---

## Foundation — Phases 1 to 4, Scale Seeding & Theme (Completed `2026-12-23`)

- **Infrastructure (`compose.yaml`)**: PostgreSQL 18 (`dvm-postgres18` on `127.0.0.1:5434`, mounted at `/var/lib/postgresql`) + Redis 8 (`dvm-redis8` on `127.0.0.1:6380`).
- **Backend Core (`backend/`)**: Django 6.1 + DRF + `simplejwt` + `drf-spectacular` + Celery 5.7 across 7 initial Clean Architecture bounded contexts (`accounts`, `vendors`, `catalog`, `inventory`, `cart`, `orders`, `payments`) + `shared_kernel`, guarded by AST import-boundary tests (`tests/architecture/test_clean_arch_boundaries.py`).
- **Frontend Core (`frontend/`)**: Vue 3.5 + TypeScript + Pinia + Vue Router + Tailwind CSS v4 Feature-First Clean Architecture (`domain` / `data` / `presentation`), guarded by `scripts/check-architecture.mjs`.
- **1,000-Product Scale Seed (`seed_demo_marketplace`)**: `1,000` products, `2,500` PostgreSQL 18 JSONB SKUs (with `GIN jsonb_path_ops`), `120` multi-vendor orders (`240` `SellerSubOrder`s), `10` overdue unpaid reservations, `10` approved sellers, `4` buyers, `1` admin, `1` staff (`11,644` total rows).
- **Theme & Bilingual Typography**: **Anodized Studio** Light + Dark tokens (`frontend/src/assets/main.css`), `useTheme.ts` + `ThemeToggleButton.vue`, and `Plus Jakarta Sans` + `IBM Plex Sans Thai` + `JetBrains Mono` (`frontend/index.html`).

---

## UI/UX & Router Polish Pass (Completed `2026-12-23`)

| # | Issue Fixed | Root Cause | Key Files Changed | Verification |
| :--- | :--- | :--- | :--- | :--- |
| **Fix 1** | Narrow/mobile responsive overflow & 2-line crushed buttons | Header lacked `flex-wrap` / mobile sub-nav; `BaseButton` & `BaseBadge` lacked `whitespace-nowrap`; 2-col product grid started too early at `640px` | `StorefrontLayout.vue`, `SellerDashboardLayout.vue`, `AdminLayout.vue`, `BaseButton.vue`, `BaseBadge.vue`, `BaseCard.vue`, `ProductCard.vue`, `ProductListPage.vue` | `scrollWidth <= innerWidth` at `390x844` & `620x900` |
| **Fix 2** | `Buyer → Seller → Admin` + Browser Back hitting `403` | Role quick-switch used `router.push()` stacking `/seller` in history; guard pushed `/forbidden` on `popstate` | `DevQuickSwitchBar.vue`, `guards.ts`, `guards.spec.ts`, `ForbiddenPage.vue` | Vitest `popstate` spec + live Back navigation verified |
| **Fix 3** | Unstyled OS black `<select>` dropdown overlapping headings | Native HTML `<select>` used in filters & product builder | `BaseSelect.vue`, `BaseSelect.spec.ts`, `ProductListPage.vue`, `SellerProductBuilder.vue` | `0` native `<select>` elements; keyboard + outside-click tested |
| **Fix 4** | Real-time search flashing/collapsing entire product grid | `v-else-if="isLoading"` unmounted all 12 `<ProductCard>` nodes on every debounced refetch; no stale-response guard | `ProductListPage.vue`, `ProductListPage.spec.ts` | Keep-Previous-Data (`isInitialLoading` vs `isRefreshing`) + `latestRequestId` race guard |
| **Fix 5** | Search `×` cancel icon displaced 96px inward & hidden on blur | `pr-24` pushed Chromium's native `::-webkit-search-cancel-button` inward | `main.css`, `ProductListPage.vue`, `ProductListPage.spec.ts` | Native cancel hidden; custom `Clear search` button flush at `10px` right inset |
| **Fix 6** | Weird `Cart ( 0 )` spacing, Cart visible on `/auth/login`, & unclear dev bar | `BaseButton` flex `gap-2` split `"Cart ("`, `0`, `")"`; dev switcher looked like site nav | `StorefrontLayout.vue`, `DevQuickSwitchBar.vue`, `StorefrontLayout.spec.ts` | Shopping cart icon + orange count pill (`> 0` only), hidden on `/auth/*` & admin/seller; `DEV AUTO-LOGIN` + `Guest` + `Hide/Show` |

---

## Wave 1 — Discovery & Media: Tasks 1–3 (Completed `2026-12-24`)

### Task 1: Product Image Gallery & Media Upload
- **Backend**:
  - Migration: `apps/catalog/migrations/0002_productimagemodel.py` (`product_images` table).
  - Pure-Python magic-byte validation (PNG / JPEG / WebP, max 5 MB, zero Pillow dependency) in `apps/catalog/infrastructure/adapters/media_storage.py` (`LocalMediaStorageAdapter` implementing `MediaStoragePort`).
  - Use Cases: `UploadProductImageUseCase`, `DeleteProductImageUseCase` (`apps/catalog/application/use_cases/manage_product_images.py`).
  - Endpoints: `POST /api/v1/catalog/seller/products/<product_id>/images/`, `DELETE /api/v1/catalog/seller/products/<product_id>/images/<image_id>/`, dev `MEDIA_URL` serving in `config/urls.py`.
- **Frontend**:
  - Added `/media` proxy in `frontend/vite.config.ts` and `FormData` multipart support in `src/core/http/http-client.ts`.
  - Added 16:9 cover image + geometric placeholder in `ProductCard.vue`, thumbnail gallery viewer in `ProductDetailPage.vue`, and cover image uploader + preview in `SellerProductBuilder.vue`.

### Task 2: Dynamic PostgreSQL 18 `JSONB` Attribute & Price Range Filtering
- **Backend**:
  - Extended `ProductFilterCriteria` & `DjangoCatalogRepository.search_active_products()` with `attr_<key>=<value>` JSONB containment (`skus__attributes__contains`) + `.distinct()`.
  - Added Redis-cached `GET /api/v1/catalog/facets/?category=<slug>` returning min/max satang price bounds and distinct active SKU JSONB attribute facets (invalidated on product creation/status change).
- **Frontend**:
  - Added collapsible **Price Range (`Min`/`Max` THB) & Dynamic JSONB Spec Filters** + dismissible active filter chips synced to URL query params in `ProductListPage.vue`.

### Task 3: Public Vendor Storefront Page (`/stores/:slug`)
- **Backend**:
  - Added Redis-cached `get_approved_by_slug()` in `DjangoVendorRepository` + `GetPublicVendorStoreQuery` + `GET /api/v1/vendors/stores/<slug>/` (`AllowAny`).
  - Added `store_slug` to `ProductSummary` / `ProductDetail` (same batched query, zero extra SQL queries) and `?store_slug=` filtering on `/api/v1/catalog/products/`.
- **Frontend**:
  - Added route `/stores/:slug` (`src/core/router/index.ts`) -> `src/features/vendors/presentation/pages/PublicStorefrontPage.vue` (parallel `Promise.all` fetch + 404 fallback) linked from `ProductCard.vue` and `ProductDetailPage.vue`.

- **Wave 1 Verification**: `backend/tests/wave1/test_wave1_media_facets_storefront.py` passed (`20/20` backend tests, constant `6` SQL queries on 24-item catalog page).

---

## Wave 2 — Core Commerce Invariants: Tasks 4–7 (Completed `2026-12-24`)

### Task 4: Verified Buyer Reviews & Star Ratings (`apps/reviews`)
- **Backend**:
  - New bounded context `apps/reviews` + migration `apps/reviews/migrations/0001_initial.py` (`product_reviews` table with `CheckConstraint(1 <= rating <= 5)` and `UniqueConstraint(product_id, buyer_user_id)`).
  - Cross-module `ReviewPurchaseVerificationPort` verifies buyer holds a `DELIVERED` `SellerSubOrder` containing one of the product's SKUs (returns `403` before delivery, `409` on duplicate).
  - Endpoints: `GET/POST /api/v1/reviews/products/<uuid:product_id>/`.
- **Frontend**:
  - Added `src/core/design-system/StarRating.vue` + `src/features/reviews/` (`domain`, `data`, `presentation/components/ProductReviewsSection.vue`) mounted in `ProductDetailPage.vue`.

### Task 5: Multi-Vendor Promo Codes & Exact Satang Allocation (`apps/orders`)
- **Backend**:
  - Migration `apps/orders/migrations/0002_ordermodel_coupon_code_ordermodel_discount_satang_and_more.py` (`coupons` table with `CheckConstraint(used_count <= max_uses)` + `coupon_code`/`discount_satang` on `OrderModel` & `SellerSubOrderModel`).
  - Pure-domain `allocate_discount_across_sub_orders()` using the **Largest-Remainder Method** so `sum(sub_order.discount_satang) == order.discount_satang` with zero 1-satang rounding loss; locks coupon row with `select_for_update()` during checkout.
  - Endpoints: `POST /api/v1/orders/coupons/preview/`, `GET/POST /api/v1/orders/admin/coupons/`.
  - Seeded live demo promo codes: `WELCOME10` (10% off orders >= ฿500) and `AUDIO500` (฿500 off orders >= ฿2,000).
- **Frontend**:
  - Live promo code preview & discount breakdown on `CheckoutPage.vue` + Admin Coupon Manager in `AdminPortalHomePage.vue`.

### Task 6: Saved Shipping Address Book (`apps/accounts`)
- **Backend**:
  - Migration `apps/accounts/migrations/0002_shippingaddressmodel.py` (`shipping_addresses` table with PostgreSQL **Partial Unique Index** `uq_one_default_address_per_user` on `user WHERE is_default = true`).
  - Endpoints: `GET/POST /api/v1/auth/addresses/`, `PATCH/DELETE /api/v1/auth/addresses/<uuid:address_id>/`.
- **Frontend**:
  - Added `AddressRepository` (`src/features/auth/`) and saved address selector cards + auto-save checkbox on `CheckoutPage.vue`.

### Task 7: Partial Sub-Order Cancellation & Idempotent Partial Refund (`orders` + `inventory` + `payments`)
- **Backend**:
  - Extended `InventoryRepository.release_order_reservations()` with optional `sku_ids` filter for releasing only one store's reservations on unpaid partial cancel.
  - Added `IssueSubOrderPartialRefundUseCase` in `apps/payments` using deterministic idempotency key `partial-refund:<sub_order_id>`.
  - Added `CancelBuyerSubOrderUseCase` + `POST /api/v1/orders/<order_id>/sub-orders/<sub_order_id>/cancel/` (handles both `awaiting_payment` stock release and `processing` restock + partial refund while leaving other vendors' sub-orders active).
- **Frontend**:
  - Added accessible `src/core/design-system/BaseModal.vue` and per-vendor `"Cancel Store Items"` confirmation flow on `OrderDetailPage.vue`.

- **Wave 2 Verification**: `backend/tests/wave2/test_wave2_reviews_coupons_addresses_partial_cancel.py` passed (`21/21` backend tests, `20/20` Vitest tests, `0` Clean Arch violations).

---

## Wave 3 — Scale, Async & Contract Reliability: Tasks 8–10 (Completed `2026-12-24`)

### Task 8: UUIDv7 Keyset (Cursor) Pagination & `EXPLAIN ANALYZE` Benchmark
- **Backend**:
  - Added `DjangoCatalogRepository.search_active_products_cursor()` (`WHERE id < cursor ORDER BY id DESC LIMIT limit + 1`) + `GET /api/v1/catalog/products/cursor/`.
  - Verified strictly descending UUIDv7 traversal (zero duplicates) and PostgreSQL 18 `EXPLAIN (ANALYZE, FORMAT JSON)` index plan in `tests/wave3/test_wave3_cursor_notifications_openapi.py`.
- **Frontend**:
  - Added `useIntersectionObserver.ts` composable and `Pages` vs `UUIDv7 Infinite Scroll` toggle with `"Load More (UUIDv7 Cursor)"` sentinel on `ProductListPage.vue`.

### Task 9: Transactional Outbox + Celery Notifications & Header Bell (`apps/notifications`)
- **Backend**:
  - New bounded context `apps/notifications` + migration `apps/notifications/migrations/0001_initial.py` (`outbox_events` & `notifications` tables).
  - `TransactionalOutboxDispatcher` + Celery task `notifications.process_outbox_event` defer delivery strictly to `transaction.on_commit(...)` so rolled-back transactions emit zero notifications.
  - Hooked into `MarkOrderPaidUseCase` and `AdvanceSubOrderFulfillmentUseCase` via `OrderNotificationPort`.
  - Endpoints: `GET /api/v1/notifications/`, `POST /api/v1/notifications/<id>/read/`, `POST /api/v1/notifications/read-all/`.
- **Frontend**:
  - Added `src/features/notifications/` + `NotificationBell.vue` dropdown with unread count badge and `"Mark all as read"` mounted in `StorefrontLayout.vue` and `SellerDashboardLayout.vue`.

### Task 10: OpenAPI → TypeScript Contract Generation & Playwright E2E Suite
- **Backend**:
  - Exported canonical `backend/openapi.yaml` via `uv run python manage.py spectacular --validate --file openapi.yaml` + added schema-drift regression test in `tests/wave3/test_wave3_cursor_notifications_openapi.py`.
- **Frontend**:
  - Installed `openapi-typescript` and `@playwright/test` (`devDependencies` only).
  - Generated `frontend/src/core/api/openapi.generated.ts` via `npm run generate:api-types` (`126.7ms`) and added compile-time DTO compatibility test `frontend/src/core/api/openapi-contract.spec.ts`.
  - Added `frontend/playwright.config.ts` and `frontend/e2e/marketplace.spec.ts` (`npm run test:e2e`; run `npx playwright install chromium` once before terminal execution).

- **Wave 3 & Full-Project Verification Snapshot (`2026-12-24`)**:
  - Backend: `uv run ruff check .` (`0` issues), `uv run mypy .` (`0` issues across **294** source files), `spectacular --validate` (`0` warnings/errors), `uv run pytest` (**`24 passed in 16.48s`**).
  - Frontend: `npm run check:architecture` (`0` violations), `npm run type-check` (`0` errors), `npm run test:unit` (**`11` files / `21` passed**), `npm run build` (**`142` modules in `1.83s`**).
  - Live Browser E2E (`http://127.0.0.1:5173/`): Verified JSONB facets, UUIDv7 cursor `12 → 24` cards, `/stores/rama-ix-tech-depot`, product reviews section, `WELCOME10` coupon (`-฿1,914.00`), saved shipping address, order `ORD-F1E8E43CA9` payment (`MOCKPAY-97AC400666`), partial cancel modal, and header Notification Bell delivery + `Mark all as read`.

---

## Wave 4 — Search Engine & Wishlist: Tasks 11–12 (Completed `2026-12-24`)

### Task 11: PostgreSQL 18 Full-Text Search (`tsvector`) + Typo Tolerance (`pg_trgm`) & Autocomplete
- **Backend (`apps/catalog`)**:
  - Migration `apps/catalog/migrations/0003_wishlistitemmodel_and_more.py`: enabled `TrigramExtension()` (`pg_trgm`) and added `GinIndex(fields=["name"], name="idx_products_name_trgm", opclasses=["gin_trgm_ops"])`.
  - Upgraded `DjangoCatalogRepository.search_active_products()` & `search_active_products_cursor()` with `SearchVector("name", weight="A") + SearchVector("description", weight="B")`, `SearchQuery(term, search_type="websearch")`, `SearchRank`, and `TrigramWordSimilarity(term, "name") >= 0.35` so typos like `"keybord"` match `"Precision 75% Keyboard"` cleanly.
  - Added `GET /api/v1/catalog/autocomplete/?q=<term>&limit=6` (`AllowAny`).
- **Frontend (`features/catalog`)**:
  - Added keyboard-navigable (`ArrowDown` / `ArrowUp` / `Enter` / `Escape`) Search Autocomplete dropdown (`role="listbox"`) inside `ProductListPage.vue` showing matched products, categories, and prices.

### Task 12: Buyer Wishlist / Favorites & Back-in-Stock Outbox Alerts
- **Backend (`apps/catalog` + `apps/inventory` + `apps/notifications`)**:
  - Added `WishlistItemModel` (`wishlist_items` table with `UniqueConstraint(user_id, product)` and `notify_back_in_stock` flag) + `GET /api/v1/catalog/wishlist/`, `POST/DELETE /api/v1/catalog/wishlist/<uuid:product_id>/`.
  - Hooked `StockRestockAlertPort` into `AdjustSellerStockUseCase` (`apps/inventory`): whenever a SKU transitions `0 → >0` available units, pops subscribed wishlist buyers via `CatalogContainer.pop_back_in_stock_subscribers_use_case()` and enqueues Transactional Outbox notifications (`"Back in stock: ..."`) via `NotificationsContainer`.
- **Frontend (`features/catalog` & `core/layouts`)**:
  - Added Pinia `useWishlistStore` with optimistic `toggleWishlist()` + `subscribeBackInStock()`.
  - Added optimistic heart icon buttons on `ProductCard.vue`, `"Save to Wishlist"` + `"Notify Me When Back in Stock"` actions on `ProductDetailPage.vue`, and `/wishlist` (`WishlistPage.vue`) linked in `StorefrontLayout.vue`.

- **Wave 4 Verification (`2026-12-24`)**:
  - Backend: `uv run ruff check .` (`0` issues), `uv run mypy .` (`0` issues across **298** source files), `spectacular --validate --file openapi.yaml` (`0` warnings/errors), `uv run pytest` (**`25 passed in 8.93s`** including `tests/wave4/test_wave4_trgm_autocomplete_and_wishlist_alerts.py`).
  - Frontend: `npm run generate:api-types` (`133.1ms`), `npm run check:architecture` (`0` violations), `npm run type-check` (`0` errors), `npm run test:unit` (**`11` files / `21` passed**), `npm run build` passed.

---

## Wave 5 — Tasks 13–16: Bulk CSV, Escrow Commission Ledger, RMA Disputes & Flash Sales (`2026-12-24`)

### Task 13: Seller Bulk CSV Import / Export & Async Validation Job
- **Backend (`apps/catalog` & `apps/orders`)**:
  - Added `ProductImportJobModel` (`catalog.0004`) + `BulkImportSellerCsvUseCase`, `ListSellerImportJobsQuery`, `DjangoCsvImportJobRepository`, and Celery task bridge `catalog.process_csv_import_job` (`apps/catalog/tasks.py`).
  - Exposed `GET/POST /api/v1/catalog/seller/imports/` (supports both multipart `.csv` upload and raw `csv_text` with row-level error reporting up to 200 rows per batch), `GET /api/v1/catalog/seller/exports/products.csv` (`StreamingHttpResponse`), and `GET /api/v1/orders/seller/exports/sub-orders.csv` (`StreamingHttpResponse`).
- **Frontend (`features/seller`)**:
  - Added `SellerCsvToolsPanel.vue` in Seller Studio (`/seller`) supporting `.csv` upload, quick CSV paste import, per-row validation error inspection, and authenticated streaming CSV downloads.

### Task 14: Marketplace Commission (5%), Escrow & Seller Payout Double-Entry Ledger
- **Backend (`apps/payouts` + `apps/orders` hook)**:
  - Created complete Clean Architecture bounded context `apps/payouts` (`payouts.0001_initial`): `PayoutLedgerEntryModel` (`sale_credit`, `platform_fee`, `payout_debit`, `refund_clawback`), `PayoutRequestModel` (`pending`, `approved`, `paid`, `rejected`), exact `500 bps` (5%) fee calculator, and `select_for_update()` balance lock preventing overdraw.
  - Hooked `OrderPayoutPort` into `AdvanceSubOrderFulfillmentUseCase` (`apps/orders`): transitioning a `SellerSubOrder` to `DELIVERED` automatically posts immutable `sale_credit` and `-5% platform_fee` ledger entries.
  - Exposed `/api/v1/payouts/seller/wallet/`, `/api/v1/payouts/seller/requests/`, `/api/v1/payouts/admin/requests/`, and `/api/v1/payouts/admin/requests/<id>/review/`.
- **Frontend (`features/payouts`, `features/seller`, `features/admin`)**:
  - Added `features/payouts/` domain/data layers, `SellerWalletPanel.vue` in Seller Studio (`/seller`), and `Seller Payout Approvals` in `AdminPayoutsAndDisputesPanel.vue` (`/admin`).

### Task 15: Post-Delivery Return / Dispute Ticket Workflow (RMA)
- **Backend (`apps/orders`)**:
  - Added `DisputeTicketModel` (`orders.0003_disputeticketmodel`) with one-to-one constraint per `SellerSubOrderModel` and states `open -> seller_responded -> approved_refund | rejected`.
  - Added `OpenDisputeUseCase` (strictly requires `DELIVERED` shipment), `SellerRespondDisputeUseCase`, and `AdminResolveDisputeUseCase` (approving refund atomically restocks SKUs, records idempotent partial refund, posts `refund_clawback` in `apps/payouts`, transitions shipment to `refunded`, and enqueues buyer outbox notification).
  - Exposed buyer, seller, and admin dispute endpoints under `/api/v1/orders/.../dispute/` and `/api/v1/orders/*/disputes/`.
- **Frontend (`features/orders`, `features/seller`, `features/admin`)**:
  - Added `"Request Return / Dispute"` button & `BaseModal` on `DELIVERED` shipments in `OrderDetailPage.vue`, `SellerDisputesPanel.vue` in Seller Studio, and `RMA Dispute Mediation Queue` in `AdminPayoutsAndDisputesPanel.vue`.

### Task 16: Flash Sale Time-Windowed Pricing & Redis Atomic Quota Gate
- **Backend (`apps/catalog` + `apps/orders` checkout integration)**:
  - Added `FlashSaleCampaignModel`, `FlashSaleItemModel` (`catalog.0004`), and `RedisFlashSaleQuotaGate` (`apps/catalog/infrastructure/adapters/flash_sale_gate.py`) using atomic Redis `cache.add`/`incr`/`decr` pre-checks paired with PostgreSQL row-locked `sold_count` enforcement.
  - Updated `GetActiveCheckoutSkusQuery` to automatically apply live flash-sale pricing during cart & checkout, and wired `OrderFlashSalePort` into `PlaceOrderUseCase` so exhausted flash quotas atomically reject checkout with `409 Conflict`.
  - Exposed `GET /api/v1/catalog/flash-sales/active/` and `POST /api/v1/catalog/admin/flash-sales/`, and seeded a live 24-hour `"Anodized Flash Deals"` campaign (3 SKUs, `-28% OFF`, `15` quota each).
- **Frontend (`features/catalog`)**:
  - Added `useCountdown.ts` composable (+ `useCountdown.spec.ts` unit test) and `FlashSaleStrip.vue` mounted on `ProductListPage.vue` (`/`).

- **Wave 5 Verification (`2026-12-24`)**:
  - Backend: `uv run ruff check .` (`0` issues), `uv run mypy .` (`0` issues across **321** source files), `spectacular --validate --file openapi.yaml` (`0` warnings/errors), `uv run pytest` (**`29 passed in 7.91s`** including `tests/wave5/test_wave5_csv_payouts_disputes_flash_sales.py` + Clean Architecture AST boundary tests).
  - Frontend: `npm run generate:api-types` (`161.1ms`), `npm run check:architecture` (`0` boundary violations), `npm run type-check` (`0` errors), `npm run test:unit` (**`12` files / `22` tests passed**), `npm run build` (`built in 2.03s`).
  - Live Browser E2E (`http://127.0.0.1:5173/`): Verified `"Anodized Flash Deals"` live countdown strip (`23:56:42 -> 23:56:07`, `-28% OFF`, Redis quota bar `15 / 15 left`), Seller Studio (`Seller Escrow Wallet & 5% Commission Ledger`, `Post-Delivery RMA Disputes`, `Bulk CSV Catalog Import & Streaming Exports`), and Admin Control Center (`Seller Payout Approvals`, `RMA Dispute Mediation Queue`) with zero failed network requests or console errors.

---

## Documentation Suite (`2026-12-24`)

- Rewrote root `README.md` with Concept, Clean Architecture structure, Modular Monolith infrastructure topology, Quick Start, Demo Accounts, Verification Suite, and links to the topic-organized documentation hub.
- Created `docs/README.md` and 12 topic documents across 5 subfolders:
  - `docs/concept/` (`domain-overview.md`, `state-machines.md`)
  - `docs/architecture/` (`clean-architecture.md`, `backend-structure.md`, `frontend-structure.md`, `cross-module-communication.md`)
  - `docs/infrastructure/` (`infra-overview.md`, `postgresql.md`, `redis-and-celery.md`, `local-environment.md`)
  - `docs/api/` (`api-reference.md`)
  - `docs/development/` (`testing-and-quality-gates.md`, `adding-a-feature.md`)
- Verified all relative Markdown links across `README.md` and `docs/**/*.md` (`0` broken links).

---

## Upcoming Backlog (Tasks 17–20 — Pending Selection)

- [x] **Task 11**: PostgreSQL 18 Full-Text Search (`tsvector`) + Trigram Typo Tolerance (`pg_trgm`) & Autocomplete
- [x] **Task 12**: Buyer Wishlist / Favorites & Back-in-Stock Outbox Alerts
- [x] **Task 13**: Seller Bulk CSV Import / Export & Celery Async Validation Job
- [x] **Task 14**: Marketplace Commission, Escrow & Seller Payout Double-Entry Ledger (`apps/payouts`)
- [x] **Task 15**: Post-Delivery Return / Dispute Ticket Workflow (RMA)
- [x] **Task 16**: Flash Sale Time-Windowed Pricing & Redis Atomic Quota Gate
- [ ] **Task 17**: Real-Time Push via Server-Sent Events (SSE) + Redis Pub/Sub & Toast Notifications
- [ ] **Task 18**: Redis API Rate Limiting (`ScopedRateThrottle`), Security Hardening & Immutable Admin Audit Log
- [ ] **Task 19**: Bilingual Thai / English (`i18n`) Switcher (`TH` / `EN`)
- [ ] **Task 20**: Structured Observability (`X-Request-ID` JSON Logs + Metrics) & Production Docker Deployment (`compose.prod.yaml`)
