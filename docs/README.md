# Documentation index

**English** · [ภาษาไทย](th/README.md) · [Project and setup](../README.md) · [Business walkthrough](concepts.md) · [Verification history](TASK_LOG.md)

| Area | Guides |
| --- | --- |
| Marketplace | [Domain overview](concept/domain-overview.md) · [Account credentials](concept/credentials.md) · [Sign-in and token renewal](concept/session.md) · [Store approval and ownership](concept/vendor-approval.md) |
| Marketplace | [Search and suggestions](concept/search.md) · [Variant filters](concept/filters.md) · [Pages and cursor loading](concept/pagination.md) · [Product images](concept/images.md) |
| Marketplace | [Editing a product](concept/product-editing.md) · [Seller CSV imports](concept/csv-import.md) · [Wishlist restock alerts](concept/wishlist.md) · [Guest cart and sign-in](concept/cart.md) · [Saved addresses](concept/addresses.md) |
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

The [task log](TASK_LOG.md) records completed waves and the pending backlog. Still open are push delivery (17) and the admin audit log (rest of 18). Current implementation details and validation take precedence over historical task names.
