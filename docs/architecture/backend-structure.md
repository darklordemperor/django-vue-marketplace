# Backend structure

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Where does the API turn a form into an order?

A buyer submits an incomplete address. Django selects the view, then Django REST Framework (DRF) validates the request before starting checkout.

[backend/apps/orders/presentation/views.py · L65–70](../../backend/apps/orders/presentation/views.py#L65-L70)

```python
serializer = PlaceOrderRequestSerializer(data=request.data)
serializer.is_valid(raise_exception=True)
cmd = PlaceOrderCommand(
    buyer_user_id=UUID(str(request.user.pk)),
    **serializer.validated_data,
)
```

The view reads the authenticated identity and validated data. Invalid input can stop here without reserving anything.

[backend/apps/orders/container.py · L69–79](../../backend/apps/orders/container.py#L69-L79)

```python
def place_order_use_case() -> PlaceOrderUseCase:
    return PlaceOrderUseCase(
        uow=DjangoUnitOfWork(),
        order_repo=DjangoOrderRepository(),
        cart_port=OrderCartAdapter(),
        catalog_port=OrderCatalogAdapter(),
        inventory_port=OrderInventoryAdapter(),
        vendor_port=OrderVendorAdapter(),
        coupon_repo=DjangoCouponRepository(),
        flash_sale_port=OrderFlashSaleAdapter(),
    )
```

The container supplies concrete collaborators. The use case can request stock without knowing the ORM model.

## Failure and recovery

A valid form can still lose the last item. Distinguish field feedback from a later stock conflict using the error code.

## Reference

Stack: Python 3.14 (`uv`), Django 6.1, Django REST Framework, `djangorestframework-simplejwt`, `drf-spectacular`, `django-filter`, `psycopg` 3, Celery 5.7, Redis 8 client.

## Top-level layout

```text
backend/
├── config/                 # Django project: settings, root URLs, Celery app, ASGI/WSGI
│   ├── settings/
│   │   ├── base.py         # Shared settings (apps, DRF, JWT, cache, Celery Beat, OpenAPI)
│   │   ├── local.py        # Local development overrides
│   │   └── test.py         # pytest settings
│   ├── celery.py           # Celery("marketplace"), autodiscover_tasks()
│   └── urls.py             # Mounts /api/v1/<module>/, /api/docs/, /api/schema/, /health/
├── shared_kernel/          # Code shared by every module
│   ├── domain/             # DomainError hierarchy, slugs, shared value objects
│   ├── application/        # AbstractUnitOfWork, pagination types
│   ├── infrastructure/     # UUIDv7TimestampedModel base, DjangoUnitOfWork
│   └── presentation/       # custom_exception_handler, HealthCheckAPIView
├── apps/                   # One Django app per bounded context
│   ├── accounts/  vendors/  catalog/  inventory/  cart/
│   ├── orders/    payments/ payouts/  reviews/    notifications/
├── tests/                  # pytest suites (architecture, per-phase, per-wave)
├── openapi.yaml            # Generated OpenAPI 3 schema (source for frontend types)
└── pyproject.toml          # Dependencies, ruff, mypy, pytest config
```

## Inside one module

Using `apps/orders/` as the reference:

```text
apps/orders/
├── domain/
│   ├── entities.py          # Order, SellerSubOrder, Coupon + transition rules, discount allocation
│   ├── value_objects.py     # OrderStatus, FulfillmentStatus, ShippingAddressSnapshot
│   ├── exceptions.py        # OrderNotFoundError, InvalidOrderStateTransitionError, ...
│   └── repositories.py      # OrderRepository / CouponRepository Protocols
├── application/
│   ├── dto.py               # PlaceOrderCommand, OrderDetailResult, ...
│   ├── ports.py             # OrderCartPort, OrderCatalogPort, OrderInventoryPort, OrderPayoutPort, ...
│   └── use_cases/
│       ├── place_order.py
│       ├── order_lifecycle.py
│       ├── coupons.py
│       ├── disputes.py
│       └── expire_and_analytics.py
├── infrastructure/
│   ├── persistence/
│   │   ├── models.py        # OrderModel, SellerSubOrderModel, OrderItemModel, CouponModel, DisputeTicketModel
│   │   ├── mappers.py       # ORM row → domain entity
│   │   ├── repositories.py  # DjangoOrderRepository, DjangoCouponRepository
│   │   └── dispute_repository.py
│   ├── adapters/
│   │   └── module_adapters.py  # Implement ports by calling other modules' containers
│   └── tasks.py             # Celery task bodies
├── presentation/
│   ├── serializers.py       # Request validation + response shapes
│   ├── views.py             # Thin APIViews: validate → container use case → serialize
│   └── urls.py
├── management/commands/expire_overdue_orders.py
├── migrations/
├── container.py             # Composition root (DI)
├── models.py                # Re-exports ORM models so Django discovers them
├── tasks.py                 # Celery discovery bridge
└── apps.py
```

Every module follows this shape. Smaller modules (for example `payouts`) keep `use_cases.py` as a single file.

## Request flow

[Open the backend sequence](backend-architecture.svg)

```mermaid
sequenceDiagram
  participant C as Client
  participant V as APIView (presentation)
  participant K as Container
  participant U as UseCase (application)
  participant R as Repository (infrastructure)
  participant DB as PostgreSQL
  C->>V: HTTP request + JWT
  V->>V: Serializer.is_valid()
  V->>K: OrdersContainer.place_order_use_case()
  K-->>V: use case wired with repos/adapters
  V->>U: execute(command)
  U->>R: get / lock / save (inside UnitOfWork)
  R->>DB: SQL
  DB-->>R: rows
  R-->>U: domain entities
  U-->>V: result DTO
  V-->>C: Serializer(result).data
```

A view never touches the ORM. If a domain error is raised, `custom_exception_handler` returns:

```json
{ "error": { "code": "empty_checkout", "message": "Cannot place an order with an empty cart.", "details": {} } }
```

## Management commands

| Command | Module | Purpose |
| :--- | :--- | :--- |
| `seed_demo_marketplace --products 1000 --orders 120` | `catalog` | Seeds users, stores, 1,000 products and sample orders |
| `expire_overdue_orders` | `orders` | One-shot version of the Celery expiry sweep |

## Settings highlights (`config/settings/base.py`)

| Setting | Value |
| :--- | :--- |
| Default authentication | `JWTAuthentication` |
| Default permission | `IsAuthenticated` (public views opt out with `AllowAny`) |
| Pagination | `PageNumberPagination`, `PAGE_SIZE = 20` by default. The public catalog view explicitly defaults to 12 |
| JWT lifetimes | Access 30 min, refresh 7 days, rotation + blacklist after rotation |
| Cache | `RedisCache` at `REDIS_URL` |
| Celery broker/result | `REDIS_URL` |
| Rate limits | `ScopedRateThrottle` on sign-in, registration, account emails, coupon preview and payment |
| Request id | `ObservabilityMiddleware` returns `X-Request-ID`. See [logs and metrics](../infrastructure/production.md#logs) |
| Time zone | `UTC` |

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/phase3`. Expect the suite to pass. Trace the multi-vendor fixture through reservation, payment and refund.

Related · [Domain overview](../concept/domain-overview.md)

---

Previous · [Clean architecture](../architecture/clean-architecture.md) · Next · [Cross-module communication](../architecture/cross-module-communication.md)
