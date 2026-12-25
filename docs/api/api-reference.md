# REST API reference

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · API

## Which contract describes the checkout button?

A client author needs the request fields and response type for placing an order. The URL configuration routes calls and the generated schema records their public shape.

```mermaid
flowchart TD
    A["Client"] --> B["Versioned route"] --> C["DRF response"]
```

[backend/config/urls.py · L24–30](../../backend/config/urls.py#L24-L30)

```python
path("api/v1/auth/", include("apps.accounts.presentation.urls")),
path("api/v1/vendors/", include("apps.vendors.presentation.urls")),
path("api/v1/catalog/", include("apps.catalog.presentation.urls")),
path("api/v1/inventory/", include("apps.inventory.presentation.urls")),
path("api/v1/cart/", include("apps.cart.presentation.urls")),
path("api/v1/orders/", include("apps.orders.presentation.urls")),
path("api/v1/payments/", include("apps.payments.presentation.urls")),
```

Django prefixes each included URL group. Append the module route once when using the frontend base URL.

[backend/tests/wave3/test_wave3_cursor_notifications_openapi.py · L128–133](../../backend/tests/wave3/test_wave3_cursor_notifications_openapi.py#L128-L133)

```python
"""Task 10: Ensure backend/openapi.yaml stays strictly in sync with drf-spectacular."""
schema_path = Path(__file__).resolve().parent.parent.parent / "openapi.yaml"
assert schema_path.is_file(), "Run `manage.py spectacular --file openapi.yaml` first."
buf = StringIO()
call_command("spectacular", stdout=buf)
assert schema_path.read_text(encoding="utf-8").strip() == buf.getvalue().strip()
```

The contract test compares generated schema text with the tracked snapshot. A stale file fails even if a manual request succeeds.

## Failure and recovery

An unchanged schema cannot establish runtime permissions or prove every mapping. Use a role-specific test for behavior and compare generated TypeScript separately.

## Reference

Base path: `/api/v1`. Interactive docs: http://127.0.0.1:8000/api/docs/ (Swagger UI). Machine-readable schema at `/api/schema/` and [backend/openapi.yaml](../../backend/openapi.yaml).

The tracked schema has 75 versioned paths with 84 operations, plus `GET /health/` outside the versioned API. The tables use shorter parameter names for readability. In particular, `/auth/access/admin/` requires a platform admin even though staff can open the administrative portal.

## Conventions

| Topic | Rule |
| :--- | :--- |
| Auth | `Authorization: Bearer <access_token>` (JWT, 30 min). Refresh with `POST /auth/refresh/` (7 days, rotated, old token blacklisted) |
| Default access | Authenticated. Public endpoints are marked **Public** below |
| Money | Integer satang (`*_satang` fields) |
| IDs | UUIDv7 strings |
| Field naming | `snake_case` on the wire; the frontend maps to `camelCase` |
| Idempotency | Checkout and payment take an `idempotency_key` |
| Errors | `{ "error": { "code", "message", "details" } }` with 400/401/403/404/409/429/502 |
| Order lists | `?page=` and `?page_size=` (default 10, max 50) return `{ items, total_count, page, page_size, total_pages }` |
| Request id | Every response has `X-Request-ID` |

### Rate limits

Counted per address, or per user when signed in. Over the limit the answer is 429. Change one with its `THROTTLE_*` variable.

| Action | Limit |
| :--- | :--- |
| Sign in (also Django admin) | 20 a minute |
| Register | 20 an hour |
| Refresh tokens | 120 a minute |
| Ask for a password reset | 10 an hour |
| Change the password | 10 an hour |
| Other account email actions | 60 an hour |
| Coupon preview, payment | 30 a minute each |

## accounts — `/auth/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| POST | `/auth/register/` | Public | Register a customer and return tokens |
| POST | `/auth/login/` | Public | Login, returns `user` and `tokens.access_token` / `tokens.refresh_token` |
| POST | `/auth/refresh/` | Public | Rotate tokens |
| POST | `/auth/logout/` | Auth | Blacklist the refresh token |
| POST | `/auth/password-reset/` | Public | Email a reset link. Always 202, so it doesn’t reveal who has an account |
| POST | `/auth/password-reset/confirm/` | Public | Set a new password with the link’s token |
| POST | `/auth/password/change/` | Auth | Change the password. Needs the current one, returns new tokens |
| POST | `/auth/email/verify/` | Public | Confirm an email with the link’s token |
| POST | `/auth/email/resend/` | Auth | Send the confirmation link again |
| GET | `/auth/me/` | Auth | Current user |
| GET, POST | `/auth/addresses/` | Auth | List or create shipping addresses |
| PATCH, DELETE | `/auth/addresses/<id>/` | Auth | Update or delete an address |
| GET | `/auth/access/seller/`, `/auth/access/admin/` | Role | Portal access probes |

## vendors — `/vendors/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| POST | `/vendors/apply/` | Customer | Apply for a store |
| GET | `/vendors/me/` | Auth | My store |
| PUT | `/vendors/me/` | Seller | Edit [name, description and shipping fee](../concept/shipping.md) |
| GET | `/vendors/stores/<slug>/` | Public | Public store profile (cached) |
| GET | `/vendors/admin/stores/` | Staff/Admin | All stores |
| POST | `/vendors/admin/stores/<id>/review/` | Admin | Approve or suspend |

## catalog — `/catalog/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/catalog/categories/` | Public | Active categories (cached) |
| GET | `/catalog/facets/` | Public | Price bounds and JSONB attribute facets |
| GET | `/catalog/autocomplete/?q=` | Public | Typo-tolerant suggestions |
| GET | `/catalog/products/` | Public | Offset-paginated search (`q`, `category`, `store_slug`, `min_price_satang`, `max_price_satang`, `attr_<key>`, `ordering`) |
| GET | `/catalog/products/cursor/` | Public | Keyset (cursor) pagination for infinite scroll |
| GET | `/catalog/products/<slug>/` | Public | Product detail with SKUs, images, live stock |
| GET | `/catalog/flash-sales/active/` | Public | Running flash-sale deals |
| GET | `/catalog/wishlist/` | Auth | My wishlist |
| POST, DELETE | `/catalog/wishlist/<product_id>/` | Auth | Save/remove, optional back-in-stock alert |
| POST | `/catalog/admin/categories/` | Admin | Create category |
| POST | `/catalog/admin/flash-sales/` | Admin | Create flash-sale campaign |
| GET, POST | `/catalog/seller/products/` | Seller | List or create own products |
| PATCH | `/catalog/seller/products/<id>/` | Seller | Edit name, description, category and prices. Needs the `version` that was opened |
| PATCH | `/catalog/seller/products/<id>/status/` | Seller | Publish / archive |
| POST | `/catalog/seller/products/<id>/images/` | Seller | Upload image (multipart), with an optional small copy in `thumbnail` |
| DELETE | `/catalog/seller/products/<id>/images/<image_id>/` | Seller | Delete image |
| GET, POST | `/catalog/seller/imports/` | Seller | CSV import jobs (multipart `file` or JSON `csv_text`). A new job can still be `pending`, so read the list again for its result |
| GET | `/catalog/seller/exports/products.csv` | Seller | Streaming CSV export |

## inventory — `/inventory/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/inventory/seller/items/` | Seller | Stock per SKU |
| POST | `/inventory/seller/skus/<sku_id>/adjust/` | Seller | Adjust stock (row-locked, writes movement) |
| GET | `/inventory/seller/skus/<sku_id>/movements/` | Seller | Movement ledger |

## cart — `/cart/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET, DELETE | `/cart/` | Auth | View or clear cart |
| PUT | `/cart/items/` | Auth | Set SKU quantity |
| DELETE | `/cart/items/<sku_id>/` | Auth | Remove SKU |
| POST | `/cart/merge/` | Auth | Merge guest cart after login |
| POST | `/cart/preview/` | Public | Price a guest cart |

## orders — `/orders/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| POST | `/orders/checkout/` | Customer | Place order (reserve stock, split by store) |
| POST | `/orders/coupons/preview/` | Customer | Preview coupon discount |
| GET | `/orders/` | Customer | My orders, in pages |
| GET | `/orders/<id>/` | Customer | Order detail |
| POST | `/orders/<id>/cancel/` | Customer | Cancel unpaid order |
| POST | `/orders/<id>/sub-orders/<sub_id>/cancel/` | Customer | Cancel one store's items. Also when packed, if 5 days late or the shop is suspended |
| POST | `/orders/<id>/sub-orders/<sub_id>/dispute/` | Customer | Report a problem: within 7 days of delivery, or after 14 days on its way |
| POST | `/orders/<id>/sub-orders/<sub_id>/confirm-receipt/` | Customer | The parcel arrived and is fine. Releases the seller’s money |
| GET | `/orders/disputes/` | Customer | My disputes |
| GET | `/orders/seller/sub-orders/` | Seller | Shipment queue, in pages |
| POST | `/orders/seller/sub-orders/<id>/fulfillment/` | Seller | `packed` / `shipped` / `delivered` |
| GET | `/orders/seller/analytics/` | Seller | Store KPIs |
| GET | `/orders/seller/exports/sub-orders.csv` | Seller | Streaming CSV export |
| GET | `/orders/seller/disputes/` | Seller | Disputes for my store |
| POST | `/orders/seller/disputes/<id>/respond/` | Seller | Respond to dispute |
| GET | `/orders/admin/analytics/` | Staff/Admin | Platform KPIs |
| GET, POST | `/orders/admin/coupons/` | Admin | List or create coupons |
| POST | `/orders/admin/expire-overdue/` | Admin | Run expiry sweep now |
| GET | `/orders/admin/disputes/` | Staff/Admin | All disputes (`?status=`) |
| POST | `/orders/admin/disputes/<id>/resolve/` | Admin | `approve_refund` or `reject` |

## payments — `/payments/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/payments/config/` | Public | Which provider is on |
| POST | `/payments/checkout/` | Customer | Mock payment (`simulate_outcome`: `succeed` / `fail`, idempotent). 403 when Stripe is on |
| POST | `/payments/checkout-sessions/` | Customer | Open a card payment page, returns `redirect_url` |
| POST | `/payments/checkout-sessions/confirm/` | Customer | Check a payment after returning (`checkout_id`) |
| POST | `/payments/webhooks/stripe/` | Stripe signature | Payment events |
| GET | `/payments/orders/<order_id>/` | Customer | Payment history |
| POST | `/payments/orders/<order_id>/refund/` | Customer | Refund what is left and restock. 409 once a shipment has shipped |

## payouts — `/payouts/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/payouts/seller/wallet/` | Seller | Balances (`held_satang` is [on hold](../concept/payouts.md)), ledger entries, requests |
| POST | `/payouts/seller/requests/` | Seller | Request withdrawal |
| GET | `/payouts/admin/requests/` | Admin | All payout requests |
| POST | `/payouts/admin/requests/<id>/review/` | Admin | `approve` or `reject` |

## reviews — `/reviews/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET, POST | `/reviews/products/<product_id>/` | Public GET / Customer POST | List reviews or post a verified-purchase review |

## notifications — `/notifications/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/notifications/` | Auth | Notification feed |
| POST | `/notifications/<id>/read/` | Auth | Mark one read |
| POST | `/notifications/read-all/` | Auth | Mark all read |
| GET | `/notifications/stream/` | Auth | Server-sent events when there is news. `204` where the server can’t push |

## audit — `/audit/`

| Method | Path | Access | Purpose |
| :--- | :--- | :--- | :--- |
| GET | `/audit/admin/entries/` | Admin | [Admin history](../concept/admin-history.md), newest first, in pages |

## Keeping the frontend in sync

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run python manage.py spectacular --validate --file openapi.yaml
Set-Location ..\frontend
npm run generate:api-types   # writes src/core/api/openapi.generated.ts
npm run type-check
```

The [contract checks](contracts.md) cover selected DTOs and have limits. Compare generated files independently.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave3`. Expect the suite to pass. Inspect the distinct checks for cursor continuation, rollback and schema equality.

Related · [Schema and TypeScript drift](../api/contracts.md)

---

Previous · [Keyboard selection](../architecture/keyboard.md) · Next · [Schema and TypeScript drift](../api/contracts.md)
