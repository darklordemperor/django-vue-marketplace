# Domain overview

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why does one receipt lead to two parcels?

Mali buys a kettle and shoes from different stores. A SKU identifies one sellable variant. The buyer sees one order while each shop gets its own work list.

[backend/apps/orders/application/use_cases/place_order.py · L110–127](../../backend/apps/orders/application/use_cases/place_order.py#L110-L127)

```python
# Split items per vendor store with immutable price/attribute snapshots
grouped_items: dict[UUID, list[NewOrderItemSpec]] = defaultdict(list)
store_names: dict[UUID, str] = {}
for sku_id, qty in cart_quantities.items():
    meta = sku_map[sku_id]
    store_names[meta.store_id] = meta.store_name
    grouped_items[meta.store_id].append(
        NewOrderItemSpec(
            sku_id=meta.sku_id,
            product_name=meta.product_name,
            sku_code=meta.sku_code,
            variant_attributes=dict(meta.attributes),
            unit_price_satang=meta.unit_price_satang,
            quantity=qty,
            line_total_satang=meta.unit_price_satang * qty,
            flash_sale_item_id=flash_item_ids.get(sku_id),
        )
    )
```

The checkout loop uses the store identifier to collect lines. Two variants from the same shop stay together.

[backend/apps/orders/infrastructure/persistence/models.py · L99–102](../../backend/apps/orders/infrastructure/persistence/models.py#L99-L102)

```python
models.UniqueConstraint(
    fields=["order", "store_id"],
    name="seller_sub_orders_order_store_uniq",
),
```

The database enforces the grouping on a single order. Separate orders can reuse a store.

## Failure and recovery

A missing sellable variant blocks the whole purchase before a split is saved. Refresh the cart to identify unavailable lines.

## What the system is

A **multi-vendor marketplace**: many independent sellers list products on one platform, buyers check out a single cart that contains items from several stores, and the platform takes a commission before paying sellers out.

This domain was chosen as a learning project because it exercises most backend and frontend concepts at once: authentication and roles, tenant isolation (a seller sees only their own store), money handling, stock concurrency, multi-step state machines, background jobs, and caching.

## Actors and roles

The `UserRole` value object (`backend/apps/accounts/domain/value_objects.py`) defines four roles. DRF permission classes in `apps/accounts/presentation/permissions.py` map to them.

| Role | Permission class | What they do | Frontend portal |
| :--- | :--- | :--- | :--- |
| `customer` | `IsCustomer` | Browse, cart, checkout, pay, review, wishlist, open disputes | `/` storefront, `/orders`, `/wishlist` |
| `seller` | `IsSeller` | Manage own store products, SKUs, stock, shipments, wallet, CSV import/export, answer disputes | `/seller` |
| `staff` | `IsStaffOrAdmin` | Read-only platform moderation and analytics | `/admin` |
| `admin` | `IsPlatformAdmin` | Approve stores, manage categories and coupons, settle payouts, resolve disputes, create flash sales | `/admin` |

A customer becomes a seller by applying for a store (`/seller/apply`). An admin approves the store, and the user's role is promoted.

## Bounded contexts (modules)

Each context is a Django app under `backend/apps/` and owns its own tables. No module reads another module's tables directly. See [cross-module-communication.md](../architecture/cross-module-communication.md).

| Module | Owns | Key concepts |
| :--- | :--- | :--- |
| `accounts` | `users`, `shipping_addresses` | Registration, JWT login/refresh/logout, password reset, email confirmation, roles, address book |
| `vendors` | `vendor_stores` | Store application, approval/suspension, public store page, shipping fee |
| `catalog` | `categories`, `products`, `product_skus`, `product_images`, `wishlist_items`, `product_import_jobs`, `flash_sale_campaigns`, `flash_sale_items` | Products with JSONB SKU variants, search, facets, autocomplete, wishlist, CSV import, flash sales |
| `inventory` | `stock_items`, `stock_movements`, `stock_reservations` | Available/reserved stock, stock movement history, TTL reservations |
| `cart` | `carts`, `cart_items` | Server cart, guest cart merge on login |
| `orders` | `orders`, `seller_sub_orders`, `order_items`, `coupons`, `dispute_tickets` | Checkout, per-store order splitting, fulfillment, coupons, RMA disputes, analytics |
| `payments` | `payment_transactions`, `gateway_refunds` | Simulated payments or Stripe test mode, idempotent payment, full and partial refunds |
| `payouts` | `payout_ledger_entries`, `payout_earnings_holds`, `payout_requests` | 5% commission, seller wallet, 7-day hold, withdrawal requests, refund clawbacks |
| `reviews` | `product_reviews` | Verified-purchase reviews |
| `notifications` | `outbox_events`, `notifications` | Transactional outbox and in-app notification feed |

```mermaid
flowchart LR
  vendors --> accounts
  catalog --> vendors
  catalog --> inventory
  cart --> catalog
  orders --> cart
  orders --> catalog
  orders --> inventory
  orders --> vendors
  orders --> payments
  orders --> payouts
  orders --> notifications
  payments --> orders
  reviews --> orders
  catalog --> notifications
  inventory --> catalog
```

Arrows mean "calls the application layer of" through a port. They are never direct table access.

## Main user journeys

### 1. Seller onboarding
1. Customer applies for a store (`POST /api/v1/vendors/apply/`). Store status is `pending`.
2. Admin approves (`POST /api/v1/vendors/admin/stores/<id>/review/`). Store becomes `approved` and the user role becomes `seller`.
3. Seller creates products with one or more SKUs, each with a price and initial stock, or imports them in bulk from CSV.

### 2. Multi-vendor checkout
1. Buyer adds SKUs from several stores to the cart.
2. Checkout (`POST /api/v1/orders/checkout/`) runs in **one database transaction**:
   - reads the cart and the current sellable SKUs (flash-sale price applied if active),
   - locks the `stock_items` rows in sorted order and creates 15-minute reservations,
   - claims flash-sale quota if relevant,
   - applies a coupon and allocates the discount across stores to the exact satang,
   - creates one parent `Order` and one `SellerSubOrder` per store,
   - clears the cart.
3. For that buyer a completed retry using the same `idempotency_key` returns the same order instead of creating a duplicate.

### 3. Payment and fulfillment
1. Buyer pays (`POST /api/v1/payments/checkout/`). On success the reservations are committed and every sub-order moves to `processing`.
2. Each seller advances only their own sub-order: `packed` → `shipped` (tracking number) → `delivered`.
3. On `delivered`, the payouts module records the sale and the 5% platform fee in the seller's ledger.
4. Unpaid orders past their reservation deadline are eligible for release by a worker. Beat queues the sweep every 60 seconds when running.

### 4. After delivery
- The buyer can leave a **verified-purchase review**.
- The buyer can open an **RMA dispute** on a delivered shipment. The seller responds, and the admin approves a refund (restock, partial refund, ledger clawback) or rejects it.

### 5. Seller payout
- The seller requests a withdrawal up to their available balance. The balance check runs under a row lock to serialize competing requests against existing entries.
- The admin approves (ledger debit, status `paid`) or rejects the request.

## Money rules

- All amounts are stored as **integer satang** (`1 THB = 100 satang`) in `BigIntegerField`. CSV price input uses float conversion and rounding before storage.
- Commission is `500` basis points (5%) and is computed in `apps/payouts/domain/entities.py`.
- Coupon discounts are split across sub-orders so the parts add up exactly to the total discount.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Variant filters](../concept/filters.md)

---

Previous · [Journey index](../concepts.md) · Next · [Clean architecture](../architecture/clean-architecture.md)
