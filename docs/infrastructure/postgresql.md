# PostgreSQL 18

[← Docs index](../README.md)

Image: `postgres:18-alpine` (container `dvm-postgres18`, volume `dvm_pg18_data`). Driver: `psycopg[binary]` 3.

## Features used and why

| Feature | Where | Why |
| :--- | :--- | :--- |
| UUIDv7 primary keys | `UUIDv7TimestampedModel` (`shared_kernel/infrastructure/models.py`) | Globally unique IDs that are also time-ordered, so B-tree inserts stay sequential and keyset pagination can order by `id` |
| `timestamptz` | `created_at` / `updated_at` on every table | All times stored in UTC |
| `JSONB` + GIN index | `product_skus.attributes` | Flexible variant specs (`{"color": "Slate", "switch": "Brown"}`) with indexed `@>` containment filters |
| `pg_trgm` | Catalog search and autocomplete | Typo-tolerant matching with `TrigramWordSimilarity(term, "name") >= 0.35` (e.g. `keybord` → keyboard) |
| Full-text search (`tsvector`) | Catalog search | Ranked word search across name and description |
| `SELECT ... FOR UPDATE` | Stock, coupons, orders, disputes, payout balance | Prevents overselling and double-spending under concurrency |
| Check constraints | Totals, quantities, coupon usage | The database rejects invalid money/quantity values even if code has a bug |
| Partial / composite unique constraints | Idempotency keys, one store per sub-order, one dispute per sub-order | Business invariants enforced at the storage level |
| Conditional aggregates | Seller and admin analytics | One query computes many KPIs with `FILTER (WHERE ...)` |

## Table map

| Module | Tables |
| :--- | :--- |
| accounts | `users`, `shipping_addresses` |
| vendors | `vendor_stores` |
| catalog | `categories`, `products`, `product_skus`, `product_images`, `wishlist_items`, `product_import_jobs`, `flash_sale_campaigns`, `flash_sale_items` |
| inventory | `stock_items`, `stock_movements`, `stock_reservations` |
| cart | `carts`, `cart_items` |
| orders | `orders`, `seller_sub_orders`, `order_items`, `coupons`, `dispute_tickets` |
| payments | `payment_transactions` |
| payouts | `payout_ledger_entries`, `payout_requests` |
| reviews | `product_reviews` |
| notifications | `outbox_events`, `notifications` |

Foreign keys exist **only inside a module** (e.g. `order_items → seller_sub_orders → orders`). References to another module's rows are stored as plain `UUIDField`s such as `seller_sub_orders.store_id` or `order_items.sku_id`.

## Core order schema

```mermaid
erDiagram
  orders ||--o{ seller_sub_orders : "split per store"
  seller_sub_orders ||--o{ order_items : contains
  seller_sub_orders ||--o| dispute_tickets : "may have"
  orders {
    uuid id PK
    string order_number UK
    uuid buyer_user_id
    string status
    bigint total_satang
    string idempotency_key
    timestamptz reservation_expires_at
  }
  seller_sub_orders {
    uuid id PK
    uuid order_id FK
    uuid store_id
    string fulfillment_status
    bigint subtotal_satang
    bigint discount_satang
  }
  order_items {
    uuid id PK
    uuid sub_order_id FK
    uuid sku_id
    bigint unit_price_satang
    int quantity
    bigint line_total_satang
  }
```

Notable constraints in `orders`:

- `orders_buyer_idempotency_uniq` — unique `(buyer_user_id, idempotency_key)`, so a retried checkout returns the same order.
- `seller_sub_orders_order_store_uniq` — one sub-order per store per order.
- `orders_total_positive_check`, `order_items_positive_values_check` — amounts must be positive.
- `coupons_used_within_limit_check` — `used_count <= max_uses`.

## Concurrency strategy

### Overselling protection (checkout)

1. Lock the `stock_items` rows with `SELECT ... FOR UPDATE`, **sorted by SKU id**, so two checkouts always lock in the same order and cannot deadlock.
2. Check available quantity, move it into reserved, and write a `stock_reservations` row with a 15-minute expiry and a `stock_movements` ledger row.
3. Commit on payment; release on cancel or expiry.

### Payout overdraw protection

`DjangoPayoutRepository` locks the store's ledger rows before computing the available balance, so two simultaneous withdrawal requests cannot both pass the check.

## Indexes worth knowing

| Index | Purpose |
| :--- | :--- |
| `idx_orders_buyer_created` | Buyer order history |
| `idx_orders_status_expires` | Expiry sweep finds overdue unpaid orders quickly |
| `idx_sub_orders_store_status` | Seller shipment queue and analytics |
| `idx_dispute_buyer`, `idx_dispute_store`, `idx_dispute_status` | Dispute lists per role |
| GIN on `product_skus.attributes` | JSONB attribute filters |

## Query-count discipline

List endpoints use `select_related` and `prefetch_related`. Tests assert fixed query counts with `django_assert_num_queries` (for example, the catalog list runs **6** queries no matter how many products are returned).

## Migrations

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run python manage.py makemigrations <module>
uv run python manage.py migrate
```

Next: [redis-and-celery.md](redis-and-celery.md)
