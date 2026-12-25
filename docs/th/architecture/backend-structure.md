# โครงสร้างแบ็กเอนด์

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/backend-structure.md)

## API แปลงข้อมูลฟอร์มเป็นคำสั่งซื้อที่ตรงไหน?

ผู้ซื้อส่งข้อมูลที่อยู่ที่ไม่ครบถ้วน Django จะเลือก view ที่ตรงกัน จากนั้น Django REST Framework (DRF) จะตรวจสอบความถูกต้องของคำขอก่อนเริ่มกระบวนการเช็กเอาต์

[backend/apps/orders/presentation/views.py · L65–70](../../../backend/apps/orders/presentation/views.py#L65-L70)

```python
serializer = PlaceOrderRequestSerializer(data=request.data)
serializer.is_valid(raise_exception=True)
cmd = PlaceOrderCommand(
    buyer_user_id=UUID(str(request.user.pk)),
    **serializer.validated_data,
)
```

view จะอ่านตัวตนของผู้ใช้ที่ยืนยันตัวตนแล้วและข้อมูลที่ผ่านการตรวจสอบ ข้อมูลที่ไม่ถูกต้องจะถูกหยุดไว้ตรงนี้โดยยังไม่จองสต็อกใดๆ

[backend/apps/orders/container.py · L69–79](../../../backend/apps/orders/container.py#L69-L79)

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

container จะส่งตัวทำงานจริง (concrete collaborators) เข้าไปให้ ทำให้ use case สามารถขอจองสต็อกได้โดยไม่ต้องรู้จักโมเดล ORM

## ความล้มเหลวและการกู้คืน

แม้ฟอร์มจะกรอกถูกต้องก็อาจพลาดสินค้าชิ้นสุดท้ายได้ ควรแยกแยะระหว่างข้อความแจ้งเตือนรายฟิลด์กับข้อขัดแย้งด้านสต็อกที่เกิดขึ้นภายหลังโดยดูจาก error code

## อ้างอิง

สแตกเทคโนโลยี: Python 3.14 (`uv`), Django 6.1, Django REST Framework, `djangorestframework-simplejwt`, `drf-spectacular`, `django-filter`, `psycopg` 3, Celery 5.7, ไคลเอนต์ Redis 8

## โครงสร้างระดับบนสุด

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

## โครงสร้างภายในหนึ่งโมดูล

ใช้ `apps/orders/` เป็นตัวอย่างอ้างอิง:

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

ทุกโมดูลมีโครงสร้างแบบนี้ โมดูลที่เล็กกว่า (เช่น `payouts`) จะเก็บ `use_cases.py` ไว้เป็นไฟล์เดียว

## ลำดับการทำงานของคำขอ (Request flow)

[เปิดแผนภาพลำดับการทำงานของแบ็กเอนด์](../../architecture/backend-architecture.svg)

```mermaid
sequenceDiagram
  participant C as Client
  participant V as APIView (presentation)
  participant K as Container
  participant U as UseCase (application)
  participant R as Repository (infrastructure)
  participant DB as PostgreSQL
  C->>V: คำขอ HTTP + JWT
  V->>V: Serializer.is_valid()
  V->>K: OrdersContainer.place_order_use_case()
  K-->>V: use case ที่ผูกกับ repo และ adapter แล้ว
  V->>U: execute(command)
  U->>R: ดึงข้อมูล / ล็อก / บันทึก (ภายใน UnitOfWork)
  R->>DB: SQL
  DB-->>R: แถวข้อมูล
  R-->>U: domain entities
  U-->>V: result DTO
  V-->>C: Serializer(result).data
```

view จะไม่แตะต้อง ORM โดยตรง หากมีการโยน domain error ขึ้นมา `custom_exception_handler` จะตอบกลับในรูปแบบนี้:

```json
{ "error": { "code": "empty_checkout", "message": "Cannot place an order with an empty cart.", "details": {} } }
```

## คำสั่งจัดการ (Management commands)

| คำสั่ง | โมดูล | วัตถุประสงค์ |
| :--- | :--- | :--- |
| `seed_demo_marketplace --products 1000 --orders 120` | `catalog` | สร้างข้อมูลตัวอย่างผู้ใช้ ร้านค้า สินค้า 1,000 รายการ และคำสั่งซื้อตัวอย่าง |
| `expire_overdue_orders` | `orders` | รันการกวาดล้างคำสั่งซื้อที่หมดอายุแบบครั้งเดียว (เทียบเท่า Celery expiry sweep) |

## การตั้งค่าสำคัญ (`config/settings/base.py`)

| การตั้งค่า | ค่าที่ใช้ |
| :--- | :--- |
| การยืนยันตัวตนเริ่มต้น | `JWTAuthentication` |
| สิทธิ์เริ่มต้น | `IsAuthenticated` (view สาธารณะจะระบุ `AllowAny` แยกต่างหาก) |
| การแบ่งหน้า | `PageNumberPagination` ค่าเริ่มต้น `PAGE_SIZE = 20` โดยหน้าแคตตาล็อกสาธารณะกำหนดค่าเริ่มต้นเป็น 12 อย่างชัดเจน |
| อายุของ JWT | Access 30 นาที, refresh 7 วัน พร้อมการหมุนเวียน (rotation) และขึ้นบัญชีดำโทเคนเก่าหลังหมุนเวียน |
| แคช | `RedisCache` ที่ `REDIS_URL` |
| Celery broker/result | `REDIS_URL` |
| การจำกัดอัตรา (Rate limits) | `ScopedRateThrottle` สำหรับการเข้าสู่ระบบ สมัครสมาชิก อีเมลบัญชี การพรีวิวคูปอง และการชำระเงิน |
| Request id | `ObservabilityMiddleware` ส่งกลับ `X-Request-ID` ดูเพิ่มเติมที่ [ล็อกและเมทริกซ์](../infrastructure/production.md) |
| เขตเวลา | `UTC` |

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด และสามารถไล่ตาม fixture แบบหลายร้านค้าตั้งแต่การจองสต็อก การชำระเงิน จนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [สถาปัตยกรรมแบบ Clean Architecture](../architecture/clean-architecture.md) · ถัดไป · [การสื่อสารข้ามโมดูล](../architecture/cross-module-communication.md)
