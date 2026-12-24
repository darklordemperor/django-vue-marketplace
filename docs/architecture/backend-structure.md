# Backend Structure

[← Docs index](../README.md)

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
| `seed_demo_marketplace --products 1000 --orders 120 --reset` | `catalog` | Seeds users, stores, 1,000 products and sample orders |
| `expire_overdue_orders` | `orders` | One-shot version of the Celery expiry sweep |

## Settings highlights (`config/settings/base.py`)

| Setting | Value |
| :--- | :--- |
| Default authentication | `JWTAuthentication` |
| Default permission | `IsAuthenticated` (public views opt out with `AllowAny`) |
| Pagination | `PageNumberPagination`, `PAGE_SIZE = 20` |
| JWT lifetimes | Access 30 min, refresh 7 days, rotation + blacklist after rotation |
| Cache | `RedisCache` at `REDIS_URL` |
| Celery broker/result | `REDIS_URL` |
| Time zone | `UTC` |

Next: [frontend-structure.md](frontend-structure.md)
