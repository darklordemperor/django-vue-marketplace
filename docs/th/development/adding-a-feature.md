# การเพิ่มฟีเจอร์ใหม่

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · การพัฒนา · [English](../../development/adding-a-feature.md)

## การเพิ่มการกระทำใหม่สำหรับผู้ขายต้องแก้ไฟล์ไหนบ้าง?

ลองจินตนาการว่าเรากำลังเพิ่มฟีเจอร์ประกาศของร้านค้า นี่คือแบบฝึกหัดด้านการออกแบบ ให้ไล่ดู vertical slice ที่มีอยู่เดิมตั้งแต่การตรวจสิทธิ์จนถึงการจัดเก็บข้อมูลก่อนตัดสินใจเลือกสคีมา

```mermaid
flowchart TD
    A["สิทธิ์และ DTO"] --> B["Use case และ port"] --> C["Adapter"] --> D["สัญญา API และ UI"]
```

[backend/apps/orders/presentation/views.py · L272–282](../../../backend/apps/orders/presentation/views.py#L272-L282)

```python
class SellerAdvanceFulfillmentAPIView(APIView):
    """POST /api/v1/orders/seller/sub-orders/<sub_order_id>/fulfillment/."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Advance seller shipment state (processing -> packed -> shipped -> delivered)",
        request=AdvanceFulfillmentRequestSerializer,
        responses={200: SellerSubOrderResponseSerializer},
    )
```

Endpoint จัดการสถานะจัดส่งที่มีอยู่แล้วจำกัดสิทธิ์ตามบทบาทและอธิบายโครงสร้างคำขอไว้ชัดเจน การกระทำใหม่ต้องมีการทดสอบความเป็นเจ้าของระดับเรคคอร์ดด้วยเช่นกัน

[backend/apps/orders/container.py · L128–136](../../../backend/apps/orders/container.py#L128-L136)

```python
def advance_sub_order_fulfillment_use_case() -> AdvanceSubOrderFulfillmentUseCase:
    return AdvanceSubOrderFulfillmentUseCase(
        uow=DjangoUnitOfWork(),
        order_repo=DjangoOrderRepository(),
        vendor_port=OrderVendorAdapter(),
        payout_port=OrderPayoutAdapter(),
        dispute_repo=DjangoDisputeRepository(),
        notification_port=OrderNotificationAdapter(),
    )
```

Container ของโมดูลทำหน้าที่เชื่อม use case เข้ากับชั้นจัดเก็บข้อมูลและโมดูลข้างเคียง ให้เก็บการนำเข้าคลาสจริง (concrete imports) ไว้ที่นี่หรือใน adapters เท่านั้น

## ความล้มเหลวและการกู้คืน

UI ที่มีชนิดข้อมูลปลอดภัย (type-safe) ก็ยังสามารถเปิดเผยข้อมูลของร้านอื่นได้หากขาดการตรวจความเป็นเจ้าของ ควรทดสอบกรณีถูกปฏิเสธสิทธิ์ ข้อมูลนำเข้าไม่ถูกต้อง และการส่งซ้ำก่อนที่จะสร้างสัญญา API ใหม่ที่เปลี่ยนไป

## แนวทางอ้างอิง

ส่วนนี้อธิบายขั้นตอนการเพิ่มฟีเจอร์จากด้านในสู่ด้านนอก โดยใช้ตัวอย่างสมมติคือ "ประกาศร้านค้าของผู้ขาย" ในโมดูล `vendors` สามารถใช้ลำดับเดียวกันนี้ได้กับทุกฟีเจอร์

## ฝั่งแบ็กเอนด์ (Backend)

### 1. Domain (`apps/vendors/domain/`)

- เพิ่มหรือขยาย entity หรือ value object ในรูปแบบ frozen dataclass
- ใส่กฎทางธุรกิจไว้ในเมธอด (เช่น `Announcement.ensure_valid_window()`)
- ยกข้อผิดพลาดจาก `shared_kernel.domain.exceptions` (`ValidationDomainError`, `ConflictDomainError`, ...)
- เพิ่มเมธอดใน `Protocol` ของ repository ใน `domain/repositories.py`
- **ห้าม import ของ Django เด็ดขาด**

### 2. Application (`apps/vendors/application/`)

- เพิ่ม command/result DTO ใน `dto.py`
- เพิ่มคลาส use case ที่มี `__init__(*, uow, repo, ...ports)` และเมธอด `execute()` เพียงตัวเดียว
- หากต้องใช้งานโมดูลอื่น ให้ประกาศ `Protocol` ใน `ports.py` ห้าม import โมดูลนั้นโดยตรง
- หุ้มการเขียนข้อมูลไว้ใน `with self._uow:`

### 3. Infrastructure (`apps/vendors/infrastructure/`)

- เพิ่มโมเดล ORM ใน `persistence/models.py` (สืบทอดจาก `UUIDv7TimestampedModel`, กำหนด `db_table`, เพิ่ม constraints และ indexes)
- ส่งออกซ้ำ (re-export) ใน `apps/vendors/models.py`
- อิมพลีเมนต์เมธอดของ repository และการแปลง ORM ↔ entity
- สำหรับโมดูลอื่น ให้อิมพลีเมนต์ port ใน `adapters/module_adapters.py` โดยเรียกผ่าน container ของโมดูลนั้น (ใช้ lazy import ภายในเมธอด)
- รัน `uv run python manage.py makemigrations vendors` และ `migrate`

### 4. Composition (`apps/vendors/container.py`)

เพิ่ม static factory ที่ผูก repository, adapters และ `DjangoUnitOfWork()` เข้ากับ use case

### 5. Presentation (`apps/vendors/presentation/`)

- สร้าง request และ response serializers ใน `serializers.py`
- สร้าง `APIView` แบบบางพร้อม `permission_classes` และ `@extend_schema(...)`:
  ตรวจสอบข้อมูลนำเข้า → เรียก use case จาก container → คืนค่าผลลัพธ์ที่ซีเรียลไลซ์แล้ว
- ลงทะเบียนเส้นทางใน `urls.py`

### 6. การทดสอบ

- ทดสอบ use case ด้วย in-memory fakes (รันเร็ว ไม่ต้องใช้ฐานข้อมูล)
- ทดสอบรวม API ด้วย `APIClient` ภายใต้ `tests/<wave>/`
- รัน `ruff`, `mypy`, `pytest` แล้วตามด้วย `spectacular --validate --file openapi.yaml`

## ฝั่งฟรอนต์เอนด์ (Frontend)

### 7. ชนิดข้อมูล (Types)

รัน `npm run generate:api-types` เพื่อให้ `openapi.generated.ts` มี endpoint ใหม่รวมอยู่ด้วย

### 8. Domain (`features/vendors/domain/`)

- เพิ่มอินเทอร์เฟซของ entity (`camelCase`) ใน `entities/`
- เพิ่มเมธอดลงในอินเทอร์เฟซของ repository ใน `repositories/`
- เพิ่มคลาส use case ใน `use-cases/` หากจำเป็น
- **ห้าม import Vue, Pinia, router หรือ HTTP**

### 9. Data (`features/vendors/data/`)

- เพิ่ม DTO แบบ `snake_case`, mapper, การเรียก datasource และอิมพลีเมนต์เมธอดของ repository

### 10. DI (`src/core/di/container.ts`)

ลงทะเบียน repository หรือ use case ใหม่หากมีการสร้างเพิ่ม และอัปเดต test doubles ที่อิมพลีเมนต์อินเทอร์เฟซนั้น

### 11. Presentation (`features/vendors/presentation/` หรือฟีเจอร์พอร์ทัล)

- สร้างคอมโพเนนต์ด้วยคอมโพเนนต์จาก design system (`BaseCard`, `BaseButton`, ...) และ semantic Tailwind tokens เท่านั้น
- ดึง dependency ผ่าน `getContainer()` ห้าม import จาก `data/` โดยตรง
- จัดการสถานะกำลังโหลด (loading), ข้อผิดพลาด (`AppError`) และสถานะว่าง (empty) ให้ครบถ้วน

### 12. การตรวจสอบ

```powershell
npm run check:architecture; npm run type-check; npm run test:unit; npm run build
```

จากนั้นตรวจสอบบนเบราว์เซอร์สำหรับทุกบทบาทที่เกี่ยวข้อง และอัปเดตเอกสารพร้อม [TASK_LOG.md](../../TASK_LOG.md)

## รายการตรวจสอบ (Checklist)

- [ ] ชั้น Domain ไม่มีการ import เฟรมเวิร์ก
- [ ] Use case มีการทดสอบด้วย fake
- [ ] การเข้าถึงข้ามโมดูลทำผ่าน port และ container
- [ ] จำนวนเงินเป็นจำนวนเต็มหน่วยสตางค์
- [ ] การเขียนพร้อมกันใช้ row lock หรือ atomic counter ในจุดที่จำเป็น
- [ ] สร้าง OpenAPI ใหม่และซิงก์ชนิดข้อมูลฟรอนต์เอนด์แล้ว
- [ ] เกณฑ์คุณภาพทั้งหมดผ่าน
- [ ] อัปเดตเอกสารและ TASK_LOG เรียบร้อยแล้ว

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/architecture` ควรผ่านทั้งหมดโดยการตรวจสอบการนำเข้าทั้งสี่รายการต้องผ่าน จากโฟลเดอร์ `frontend/` ให้รัน `npm run check:architecture` และต้องไม่พบการละเมิดกฎใด ๆ

ที่เกี่ยวข้อง · [Clean architecture](../architecture/clean-architecture.md)

---

ก่อนหน้า · [การทดสอบโหลดพร้อมกันและความเร็ว](load-testing.md) · ถัดไป · [สารบัญคู่มือเดินเรื่อง](../concepts.md)
