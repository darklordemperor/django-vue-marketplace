# One basket, two shops

Mali wants a kettle for ฿600 and shoes for ฿400. Dao sells the kettle. Another shop ships the shoes. Follow their purchase to see why the receipt, shipment status and seller balance can all show different numbers.

[README](../README.md) · [ภาษาไทย](th/concepts.md) · [Guide index](#guide-index) · [Begin the reading path](concept/domain-overview.md) · [Review record](TASK_LOG.md#documentation-review)

[![One checkout produces two independent shipments](concept/split-order.png)](concept/split-order.png)

## Open the shop

Dao starts as a customer at `/seller/apply`. The [vendor review use case](../backend/apps/vendors/application/use_cases/review_vendor_store.py) updates the store and promotes its owner together after an admin approves it. The [seller portal](../frontend/src/features/seller/presentation/pages/SellerPortalHomePage.vue) can then load that store’s products. If access is denied, refresh the account and verify [approval and ownership](concept/vendor-approval.md).

Dao adds a kettle variant with its own code and stock. A [CSV job](concept/csv-import.md) can accept some rows and reject others. Check the row report before uploading again. [Images](concept/images.md) are stored separately from the catalog rows.

## Find products and sign in

1. Mali searches the [catalog page](../frontend/src/features/catalog/presentation/pages/ProductListPage.vue). It waits for a pause, sends a public `GET /api/v1/catalog/products/` and displays matching cards. Numbered pages default to 12 here. The [cursor alternative](concept/pagination.md) resumes by ID. A search result can predate a price change.
2. As a guest she selects variants. Local cart lines can be priced through `POST /api/v1/cart/preview/`. If stock is gone she can sign in and opt into a [restock alert](concept/wishlist.md).
3. [Login](../frontend/src/features/auth/presentation/pages/LoginPage.vue) obtains a session and calls the [cart merge](concept/cart.md). The authenticated merge adds available quantities to the server cart. If her session later expires, the [HTTP client](concept/session.md) can refresh and retry once.

## Place a split order

At [checkout](../frontend/src/features/orders/presentation/pages/CheckoutPage.vue), Mali enters a shipping address and previews a hypothetical 10% marketplace coupon. The preview does not reserve a redemption. Her example assumes both shops qualify, ship for free and have no flash sale. See [shipping fees](concept/shipping.md) for a shop that charges.

| Amount | Kettle | Shoes | Total |
| --- | ---: | ---: | ---: |
| Subtotal in satang | 60,000 | 40,000 | 100,000 |
| Coupon share | 6,000 | 4,000 | 10,000 |
| Buyer pays | 54,000 | 36,000 | 90,000 |
| Fee on delivery | 2,700 | 1,800 | 4,500 |
| Seller credit after fee | 51,300 | 34,200 | 85,500 |

[![Checkout sequence showing the SQL boundary and the separate quota call](architecture/checkout-sequence.svg)](architecture/checkout-sequence.svg)

```mermaid
sequenceDiagram
    participant V as CheckoutPage
    participant O as Django orders
    participant D as PostgreSQL
    participant R as Redis
    V->>O: POST checkout with address and key
    O->>D: Begin and check buyer key
    alt Existing order
        D-->>O: Saved order
    else New order
        O->>D: Read cart and lock stock by SKU
        opt Active flash sale
            O->>D: Lock item and increment sold count
            O->>R: Check counter outside SQL
        end
        O->>D: Apply coupon, save split and clear cart
    end
    O->>D: Commit on success
    O-->>V: 201 and order detail
```

The [view](../backend/apps/orders/presentation/views.py#L53-L75) takes buyer identity from the authenticated request. The [use case](../backend/apps/orders/application/use_cases/place_order.py) checks the key before reading the cart, validates sellable variants, creates holds and saves immutable line details. Vue clears its cart state and opens the new order. The diagram follows success. A raised error unwinds SQL, including the cart deletion. A saved address can survive. A surviving [Redis increment](concept/flash-sales.md) is corrected on the next claim.

## Pay and deliver

Mali chooses Pay Now in [order detail](../frontend/src/features/orders/presentation/pages/OrderDetailPage.vue). The mock `POST /api/v1/payments/checkout/` uses an order identifier, outcome and separate key. Success records an attempt, commits active holds and moves shipments to processing. The order now reads paid. The [inbox](concept/inbox.md) gets its own row after commit and queues an [order email](concept/order-emails.md) with automatic backoff retries. A failed attempt leaves payment pending.

Dao packs her shipment, supplies tracking when shipping and marks it delivered through the [seller action](../backend/apps/orders/application/use_cases/order_lifecycle.py#L239-L278). Mali presses **I Received It**, and Dao can request ฿513 assuming no prior balance or pending deductions. Without that click the money is [on hold](concept/payouts.md) for 7 days, the time Mali has to report a problem. Admin approval re-checks the current net ledger under lock and records a debit. The second shop can still be packing. [Gross sales](concept/analytics.md) and [available funds](concept/payouts.md) answer different questions.

## Resolve a problem

| Situation | What Mali or Dao should check |
| --- | --- |
| No response after placing the order | Open Orders before retrying. [One checkout key](concept/retries.md) can recover a completed request. Reloading the form changes it. |
| Stock held past 15 minutes | Check the [worker and sweep](concept/expiry.md). A schedule does not guarantee immediate release. |
| Shoes still processing | A [partial cancellation](concept/refunds.md) can refund that store while leaving the other shipment intact. |
| Parcel is late or never arrives | [Cancel or report it](concept/disputes.md). Which one depends on how far it got. |
| Kettle arrives damaged | Open a [dispute](concept/disputes.md) for that shipment. Dao can respond. Admin approval refunds ฿540, restocks the kettle and deducts ฿513 from earnings in this example. |
| Kettle works well | A [verified review](concept/reviews.md) requires a delivered purchase. A second review for the same buyer and product is rejected. |
| Confirmation missing | Check order status first, then the notification feed. A missing message alone gives no reason to pay again. |

## Operational checks

Start with the response status and redacted error code in browser Network tools. Compare the Vite health route with Django directly. [Health](../backend/shared_kernel/presentation/views.py) checks SQL. Inspect Compose service health separately and confirm a worker is consuming expiry jobs. Do not send request bodies, addresses or credentials to logs. Every response has an `X-Request-ID` to search the [logs](infrastructure/production.md#logs) with, and events that were not delivered are retried every minute.

**Implemented and verified in isolation.** The backend tests exercise split orders, refunds, notification rollback, [order emails](concept/order-emails.md), versioned [FreshCache](infrastructure/cache.md), [database timeouts](infrastructure/database-timeouts.md), [nightly cleanup](infrastructure/cleanup.md), and payout approval balance checks (`tests/wave7/`). A separate browser check reached payment confirmation. The stock lock order is visible in source. Background delivery has been run with a real worker. [Simultaneous requests](concept/concurrency.md) are tested for correct results. Daily [backups and atomic restore](infrastructure/backups.md) are exercised in CI. Local throughput can be measured with [speed_test.py](development/load-testing.md), while production hardware capacity and off-host backup replication remain operator responsibilities.

**Regression tests.** Paying after an unpaid partial cancellation, and a failed coupon after a successful Redis claim, used to go wrong. Both are fixed and covered in [wave6](../backend/tests/wave6).

## Guide index

| Area | Guides |
| --- | --- |
| Marketplace | [Domain overview](concept/domain-overview.md) · [Account credentials](concept/credentials.md) · [Sign-in and token renewal](concept/session.md) · [Store approval and ownership](concept/vendor-approval.md) |
| Marketplace | [Search and suggestions](concept/search.md) · [Variant filters](concept/filters.md) · [Pages and cursor loading](concept/pagination.md) · [Product images](concept/images.md) |
| Marketplace | [Editing a product](concept/product-editing.md) · [Seller CSV imports](concept/csv-import.md) · [Wishlist restock alerts](concept/wishlist.md) · [Guest cart and sign-in](concept/cart.md) · [Saved addresses](concept/addresses.md) · [Shop details and shipping fees](concept/shipping.md) |
| Marketplace | [Atomic checkout](concept/checkout.md) · [Duplicate checkout requests](concept/retries.md) · [Stock reservations and locks](concept/stock.md) · [Many requests at once](concept/concurrency.md) · [Coupon allocation](concept/coupons.md) |
| Marketplace | [Flash sale quotas](concept/flash-sales.md) · [Mock payment attempts](concept/payments.md) · [Order and shipment states](concept/state-machines.md) · [Unpaid order expiry](concept/expiry.md) |
| Marketplace | [Cancellation and refunds](concept/refunds.md) · [Verified purchase reviews](concept/reviews.md) · [Returns and disputes](concept/disputes.md) · [Commission and payouts](concept/payouts.md) |
| Marketplace | [Notification delivery](concept/inbox.md) · [Order notification emails](concept/order-emails.md) · [Unread messages](concept/notification-bell.md) · [Marketplace analytics](concept/analytics.md) · [Admin history](concept/admin-history.md) |
| Architecture | [Clean architecture](architecture/clean-architecture.md) · [Backend structure](architecture/backend-structure.md) · [Cross-module communication](architecture/cross-module-communication.md) · [Frontend structure](architecture/frontend-structure.md) |
| Architecture | [Route loading and guards](architecture/navigation.md) · [Display and accessibility](architecture/display.md) · [Keyboard selection](architecture/keyboard.md) · [Infinite scroll](architecture/infinite-scroll.md) |
| Architecture | [Shared cart state](architecture/cart-state.md) |
| API | [REST API reference](api/api-reference.md) · [Schema and TypeScript drift](api/contracts.md) · [HTTP errors and recovery](api/errors.md) |
| Infrastructure | [Local infrastructure](infrastructure/infra-overview.md) · [Health checks and diagnosis](infrastructure/health.md) · [Local environment](infrastructure/local-environment.md) · [Production](infrastructure/production.md) · [Automated backups](infrastructure/backups.md) |
| Infrastructure | [PostgreSQL schema](infrastructure/postgresql.md) · [Database timeouts](infrastructure/database-timeouts.md) · [Catalog query cost](infrastructure/query-cost.md) · [Redis and Celery](infrastructure/redis-and-celery.md) · [Nightly cleanup](infrastructure/cleanup.md) · [Category and facet caching](infrastructure/cache.md) |
| Development | [Testing and quality gates](development/testing-and-quality-gates.md) · [Load and speed testing](development/load-testing.md) · [Adding a feature](development/adding-a-feature.md) |

[Full database diagram](architecture/database-erd.svg) · [System overview](architecture/system-overview.svg) · [Back to the project](../README.md)
