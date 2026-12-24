# Domain Overview

[← Docs index](../README.md)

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
| `accounts` | `users`, `shipping_addresses` | Registration, JWT login/refresh/logout, roles, address book |
| `vendors` | `vendor_stores` | Store application, approval/suspension, public store page |
| `catalog` | `categories`, `products`, `product_skus`, `product_images`, `wishlist_items`, `product_import_jobs`, `flash_sale_campaigns`, `flash_sale_items` | Products with JSONB SKU variants, search, facets, autocomplete, wishlist, CSV import, flash sales |
| `inventory` | `stock_items`, `stock_movements`, `stock_reservations` | Available/reserved stock, immutable movement ledger, TTL reservations |
| `cart` | `carts`, `cart_items` | Server cart, guest cart merge on login |
| `orders` | `orders`, `seller_sub_orders`, `order_items`, `coupons`, `dispute_tickets` | Checkout, per-store order splitting, fulfillment, coupons, RMA disputes, analytics |
| `payments` | `payment_transactions` | Mock payment provider, idempotent payment, full and partial refunds |
| `payouts` | `payout_ledger_entries`, `payout_requests` | 5% commission, seller wallet, withdrawal requests, refund clawbacks |
| `reviews` | `product_reviews` | Verified-purchase reviews |
| `notifications` | `outbox_events`, `notifications` | Transactional outbox and in-app notification feed |

```mermaid
flowchart LR
  accounts --> vendors
  vendors --> catalog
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
3. The same `idempotency_key` returns the same order instead of creating a duplicate.

### 3. Payment and fulfillment
1. Buyer pays (`POST /api/v1/payments/checkout/`). On success the reservations are committed and every sub-order moves to `processing`.
2. Each seller advances only their own sub-order: `packed` → `shipped` (tracking number) → `delivered`.
3. On `delivered`, the payouts module records the sale and the 5% platform fee in the seller's ledger.
4. Unpaid orders past their reservation deadline are expired every 60 seconds by Celery Beat and their stock is released.

### 4. After delivery
- The buyer can leave a **verified-purchase review**.
- The buyer can open an **RMA dispute** on a delivered shipment. The seller responds, and the admin approves a refund (restock, partial refund, ledger clawback) or rejects it.

### 5. Seller payout
- The seller requests a withdrawal up to their available balance. The balance check runs under a row lock so two concurrent requests cannot overdraw.
- The admin approves (ledger debit, status `paid`) or rejects the request.

## Money rules

- All amounts are stored as **integer satang** (`1 THB = 100 satang`) in `BigIntegerField`. No floats are used for money.
- Commission is `500` basis points (5%) and is computed in `apps/payouts/domain/entities.py`.
- Coupon discounts are split across sub-orders so the parts add up exactly to the total discount.

Next: [state-machines.md](state-machines.md)
