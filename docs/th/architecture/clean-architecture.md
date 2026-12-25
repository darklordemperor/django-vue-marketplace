# สถาปัตยกรรมแบบ Clean Architecture

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/clean-architecture.md)

## กฎสต็อกสินค้าทำงานได้โดยไม่ต้องเปิด Django หรือไม่?

ผู้ดูแลระบบที่ต้องการเปลี่ยนกำหนดเวลาชำระเงินต้องรู้ว่าโค้ดส่วนใดสามารถทดสอบได้แบบแยกเดี่ยว กฎทิศทางการพึ่งพา (dependency rule) ช่วยให้การตัดสินใจทางธุรกิจแยกเป็นอิสระจากเฟรมเวิร์ก

[backend/tests/architecture/test_clean_arch_boundaries.py · L29–37](../../../backend/tests/architecture/test_clean_arch_boundaries.py#L29-L37)

```python
def test_domain_layers_have_zero_framework_or_outer_layer_imports() -> None:
    """Domain layer must stay pure Python (no Django, DRF, infrastructure, or presentation)."""
    forbidden_prefixes = (
        "django",
        "rest_framework",
        "rest_framework_simplejwt",
        "drf_spectacular",
        "psycopg",
    )
```

ชุดทดสอบฝั่งแบ็กเอนด์จะอ่านคำสั่ง import จากซอร์สโค้ด การ import เฟรมเวิร์กเข้ามาในโค้ดชั้น domain ถือว่าละเมิดทิศทางการพึ่งพา

[frontend/scripts/check-architecture.mjs · L55–64](../../../frontend/scripts/check-architecture.mjs#L55-L64)

```js
const forbiddenFramework =
  imp === 'vue' ||
  imp.startsWith('vue/') ||
  imp === 'pinia' ||
  imp === 'vue-router' ||
  imp.includes('/core/http') ||
  imp.includes('/data/') ||
  imp.includes('/presentation/') ||
  imp.startsWith('../data') ||
  imp.startsWith('../presentation')
```

ตัวตรวจสอบฝั่งฟรอนต์เอนด์จะคอยตรวจหาการพึ่งพาอย่าง Vue ภายในชั้น domain ของแต่ละฟีเจอร์ โดยทั้งสองตัวตรวจสอบจะวิเคราะห์จากโครงสร้างไวยากรณ์ของโค้ด

## ความล้มเหลวและการกู้คืน

การที่ตัวตรวจ import ผ่านไม่ได้ยืนยันถึงการเรียกใช้งานแบบไดนามิก (dynamic calls), raw query หรือพฤติกรรมทางธุรกิจ ควรตรวจสอบการเชื่อมต่อส่วนประกอบ (wiring) และรันเวิร์กโฟลว์ที่ได้รับผลกระทบด้วยเสมอ

## อ้างอิง

ทั้งฝั่งแบ็กเอนด์และฟรอนต์เอนด์ใช้แนวคิดเดียวกันคือ **กฎทางธุรกิจอยู่ตรงกลางและไม่รู้จักเฟรมเวิร์กใดๆ** ส่วนเฟรมเวิร์ก (Django, DRF, Vue, Pinia, HTTP) จะถูกเสียบต่อเข้ามาจากภายนอก

## กฎทิศทางการพึ่งพา (The dependency rule)

การพึ่งพาของซอร์สโค้ดจะชี้**เข้าด้านใน**เท่านั้น

```mermaid
flowchart LR
  P["presentation<br/>DRF views / หน้า Vue"] --> A["application<br/>use cases, DTOs, ports"]
  I["infrastructure / data<br/>ORM, Redis, HTTP, DTO mappers"] --> A
  A --> D["domain<br/>entities, value objects, กฎทางธุรกิจ"]
  I --> D
```

| ชั้น (Layer) | แบ็กเอนด์ (`apps/<module>/`) | ฟรอนต์เอนด์ (`features/<feature>/`) | สิ่งที่ import ได้ |
| :--- | :--- | :--- | :--- |
| Domain | `domain/` | `domain/` | ห้าม import สิ่งอื่นนอกจากไลบรารีมาตรฐานของภาษาและ `shared_kernel.domain` |
| Application | `application/` | (use case อยู่ใน `domain/use-cases/`) | เฉพาะ Domain เท่านั้น |
| Infrastructure / Data | `infrastructure/` | `data/` | Domain, application, เฟรมเวิร์ก |
| Presentation | `presentation/` | `presentation/` | Application (ผ่าน DI container), ไทป์จาก domain |

### ทำไมเรื่องนี้จึงสำคัญในโปรเจกต์นี้

- **ทดสอบง่าย (Testability)**: use case ทดสอบได้ด้วย in-memory fake ไม่จำเป็นต้องใช้ฐานข้อมูลสำหรับการทดสอบชั้น domain
- **สลับเปลี่ยนได้ (Replaceability)**: cache backend สามารถเปลี่ยนค่าได้ ส่วนการเปลี่ยนตรรกะการชำระเงินจำลอง (mock payment) ยังต้องแก้ชั้น application และ contract ร่วมด้วย
- **แยกโมดูลเป็นอิสระ (Module isolation)**: โมดูลสามารถแยกออกไปเป็นบริการเดี่ยวในภายหลังได้ เพราะโมดูลอื่นพึ่งพาเพียง port ของมันเท่านั้น

## รายละเอียดชั้นต่างๆ ของแบ็กเอนด์

| ชั้น (Layer) | สิ่งที่บรรจุอยู่ | ตัวอย่าง |
| :--- | :--- | :--- |
| `domain/` | Frozen dataclasses, value objects, domain exceptions, `Protocol` ของ repository | `orders/domain/entities.py` — `SellerSubOrder.advance_fulfillment()` ตรวจสอบการเปลี่ยนสถานะ |
| `application/` | Use cases (หนึ่งคลาส หนึ่งเมธอด `execute()`), command/result DTOs, outbound ports | `orders/application/use_cases/place_order.py` — `PlaceOrderUseCase` |
| `infrastructure/` | โมเดล Django, ตัวแปลง ORM ↔ entity, repositories, adapter ไปยังโมดูลอื่น, Celery tasks | `orders/infrastructure/persistence/repositories.py` — `DjangoOrderRepository` |
| `presentation/` | DRF `APIView`, serializers, URLs | `orders/presentation/views.py` — `CheckoutPlaceOrderAPIView` |
| `container.py` | Composition root ที่เชื่อม infrastructure เข้ากับ use cases | `OrdersContainer.place_order_use_case()` |

ธุรกรรม (Transactions) ถูกควบคุมโดยชั้น application ผ่าน `AbstractUnitOfWork` (`shared_kernel/application/unit_of_work.py`) โดยตัวทำงานจริงอย่าง `DjangoUnitOfWork` จะครอบ `transaction.atomic()` เอาไว้

Domain error (`shared_kernel/domain/exceptions.py`) จะมี `code` ที่คงที่ และถูกแปลงเป็นสถานะ HTTP โดย `shared_kernel/presentation/exception_handler.py`:

| Domain error | HTTP |
| :--- | :--- |
| `ValidationDomainError` | 400 |
| `AuthenticationDomainError` | 401 |
| `PermissionDeniedDomainError` | 403 |
| `NotFoundDomainError` | 404 |
| `ConflictDomainError` | 409 |

## รายละเอียดชั้นต่างๆ ของฟรอนต์เอนด์

| ชั้น (Layer) | สิ่งที่บรรจุอยู่ | ตัวอย่าง |
| :--- | :--- | :--- |
| `domain/entities` | TypeScript interfaces แบบ `camelCase` | `catalog/domain/entities/catalog.ts` |
| `domain/repositories` | อินเทอร์เฟซของ Repository | `orders/domain/repositories/order-repository.ts` |
| `domain/use-cases` | คลาสที่ประสานงานกับ repository | `orders/domain/use-cases/order.use-cases.ts` |
| `data/dto`, `data/mappers` | DTO แบบ `snake_case` สำหรับรับส่งข้อมูล และตัวแปลง DTO → entity | `catalog/data/mappers/catalog.mapper.ts` |
| `data/datasources`, `data/repositories` | การเรียก HTTP และคลาสทำงานจริงของ repository | `catalog/data/repositories/catalog.repository.impl.ts` |
| `presentation/` | หน้าเว็บ (Pages), คอมโพเนนต์, Pinia stores, composables | `catalog/presentation/pages/ProductListPage.vue` |

หน้าเว็บจะดึง dependency ผ่าน `getContainer()` (`src/core/di/container.ts`) เท่านั้น และจะไม่ import `data/` โดยตรง

## การบังคับใช้โดยอัตโนมัติ

ต้องรันตัวตรวจสอบ import แยกต่างหาก เพราะการบิลด์ด้วย Vite ไม่ได้เรียกสคริปต์ตรวจสอบสถาปัตยกรรม

### แบ็กเอนด์ — `backend/tests/architecture/test_clean_arch_boundaries.py`

วิเคราะห์ไฟล์ Python ทุกไฟล์ด้วย `ast` และตรวจสอบเงื่อนไขต่อไปนี้:

1. `domain/` ต้องไม่ import `django`, `rest_framework`, `drf_spectacular`, `psycopg` และต้องไม่ import `application`/`infrastructure`/`presentation`
2. `application/` ต้องไม่ import `django`, `rest_framework`, `drf_spectacular` และต้องไม่ import `infrastructure`/`presentation`
3. `presentation/` ต้องไม่ import `infrastructure` หรือ ORM `models`
4. ห้ามโมดูลใด import แพ็กเกจ `infrastructure` ของโมดูลอื่น

### ฟรอนต์เอนด์ — `frontend/scripts/check-architecture.mjs` (`npm run check:architecture`)

1. `features/*/domain/` ต้องไม่ import `vue`, `pinia`, `vue-router`, `core/http`, `data/` หรือ `presentation/`
2. `features/*/presentation/` ต้องไม่ import `data/`

ดูเพิ่มเติมที่ [testing-and-quality-gates.md](../development/testing-and-quality-gates.md)

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/architecture` ผลลัพธ์ควรผ่านทั้งหมด ทั้ง 4 เงื่อนไขการตรวจ import ควรผ่าน จากโฟลเดอร์ `frontend/` ให้รัน `npm run check:architecture` และต้องไม่พบการละเมิดใดๆ

ที่เกี่ยวข้อง · [การเพิ่มฟีเจอร์ใหม่](../development/adding-a-feature.md)

---

ก่อนหน้า · [ภาพรวมโดเมน](../concept/domain-overview.md) · ถัดไป · [โครงสร้างแบ็กเอนด์](../architecture/backend-structure.md)
