# การสื่อสารข้ามโมดูล

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/cross-module-communication.md)

## ระบบเช็กเอาต์ขอให้คลังสินค้าจองสต็อกได้อย่างไร?

ทีมที่ดูแลคำสั่งซื้อต้องจองสต็อกโดยไม่เขียนตรรกะคำนวณสต็อกซ้ำ port จะทำหน้าที่กำหนดรูปแบบคำขอ ส่วน adapter จะส่งต่อคำขอนั้นไปยังโมดูลที่เป็นเจ้าของข้อมูล

[backend/apps/orders/application/use_cases/place_order.py · L97–102](../../../backend/apps/orders/application/use_cases/place_order.py#L97-L102)

```python
self._inventory_port.reserve_stock(
    order_id=order_id,
    sku_quantities=cart_quantities,
    expires_at=expires_at,
    actor_user_id=cmd.buyer_user_id,
)
```

กระบวนการเช็กเอาต์จะส่งรหัสคำสั่งซื้อ กำหนดเวลาหมดอายุ และจำนวนสินค้าเข้ามา ทั้งหมดเป็นอาร์กิวเมนต์ภายในโปรเซสโดยไม่ต้องเปิด HTTP session รอบสอง

[backend/apps/orders/infrastructure/adapters/module_adapters.py · L67–72](../../../backend/apps/orders/infrastructure/adapters/module_adapters.py#L67-L72)

```python
InventoryContainer.reserve_order_stock_use_case().execute(
    order_id=order_id,
    lines=lines,
    expires_at=expires_at,
    actor_user_id=actor_user_id,
)
```

adapter จะเรียก container ของฝั่งคลังสินค้าในโปรเซสและธุรกรรมฐานข้อมูลเดียวกัน หากเกิดข้อผิดพลาดขึ้นก็สามารถย้อนกลับ (unwind) การเช็กเอาต์ได้ทั้งหมด

## ความล้มเหลวและการกู้คืน

port ไม่ได้มีกลไก retry หรือ timeout แยกเป็นอิสระ การรอ lock ที่ช้าจะหน่วงคำขอเว็บทั้งหมด ควรตรวจสอบธุรกรรมทั้งหมดก่อนทำซ้ำการเขียนข้อมูลใดๆ

## อ้างอิง

ในสถาปัตยกรรมแบบ modular monolith โมดูลต่างๆ ทำงานอยู่ในโปรเซสเดียวและใช้ฐานข้อมูลร่วมกัน แต่ต้องประพฤติตัวเสมือนเป็นบริการที่แยกขาดจากกัน หน้านี้จะอธิบายวิธีที่โมดูลสื่อสารกันโดยไม่ทำลายขอบเขตการแยกส่วนนั้น

## กฎเหล็ก

โมดูลควรเรียกอีกโมดูลผ่าน `container.py` (ชั้น application ของโมดูลนั้น) เท่านั้น และต้องไม่ทำสิ่งต่อไปนี้เด็ดขาด:

- import ชั้น `infrastructure` ของโมดูลอื่น (โมเดล ORM, repositories),
- query ตารางของโมดูลอื่น,
- เพิ่ม foreign key ไปยังตารางของโมดูลอื่น (การอ้างอิงข้ามโมดูลให้ใช้ `UUIDField` ธรรมดา)

การทดสอบขอบเขตข้อที่สี่จะตรวจการ import ชั้น infrastructure ข้ามโมดูล แต่ไม่สามารถบังคับความเป็นเจ้าของตารางในคำสั่ง raw SQL ได้

## Ports และ Adapters

```mermaid
flowchart LR
  subgraph orders
    UC["PlaceOrderUseCase"] --> Port["OrderInventoryPort (Protocol)"]
    Adapter["OrderInventoryAdapter"] -. นำไปใช้งานจริง .-> Port
  end
  subgraph inventory
    IC["InventoryContainer"] --> RUC["ReserveOrderStockUseCase"]
  end
  Adapter --> IC
```

1. **ฝั่งผู้เรียกใช้ (consumer)** ประกาศสิ่งที่ต้องการเป็น `Protocol` ใน `application/ports.py` (เช่น `OrderInventoryPort.reserve_stock()`)
2. ไฟล์ `infrastructure/adapters/module_adapters.py` ของฝั่งผู้เรียกใช้จะนำ port ไปใช้งานจริงโดยเรียก **container ของฝั่งผู้ให้บริการ (provider)**
3. ไฟล์ `container.py` ของฝั่งผู้เรียกใช้จะฉีด (inject) adapter เข้าไปใน use case

use case จะมองเห็นเพียง port เท่านั้น จึงสามารถทดสอบด้วย fake ได้

### Port ที่โมดูล `orders` ใช้งาน

| Port | Adapter ที่เรียกใช้ | ใช้สำหรับ |
| :--- | :--- | :--- |
| `OrderCartPort` | `CartContainer` | อ่านและล้างตะกร้าของผู้ซื้อ |
| `OrderCatalogPort` | `CatalogContainer` | ดึง SKU ที่ขายได้และราคา (รวมราคาแฟลชเซลแล้ว) |
| `OrderInventoryPort` | `InventoryContainer` | จอง ตัดสต็อก ปล่อยสต็อก และคืนสต็อก |
| `OrderVendorPort` | `VendorsContainer` | ค้นหาร้านค้าที่ได้รับอนุมัติของผู้ขาย |
| `OrderPaymentRefundPort` | `PaymentsContainer` | คืนเงินบางส่วน |
| `OrderPayoutPort` | `PayoutsContainer` | บันทึกบัญชีเมื่อส่งมอบสำเร็จและหักคืนเมื่อมีการคืนเงิน |
| `OrderFlashSalePort` | `CatalogContainer` | ขอสิทธิ์โควตาแฟลชเซลตอนเช็กเอาต์ |
| `OrderNotificationPort` | `NotificationsContainer` | เขียนเหตุการณ์ลงตาราง outbox |

## การหลีกเลี่ยง Circular Imports

สองโมดูลอาจพึ่งพากันไปมาได้ (เช่น `orders → payments` และ `payments → orders`) เพื่อป้องกันปัญหา circular import ตอนโหลดโมดูล adapter จะ import container ของอีกโมดูล **ภายในเมธอด** ดูตัวอย่างได้ใน [order adapters](../../../backend/apps/orders/infrastructure/adapters/module_adapters.py)

## ธุรกรรมข้ามโมดูล

เนื่องจากทุกอย่างทำงานในโปรเซสเดียวและฐานข้อมูลเดียว `UnitOfWork` ของ use case จึงครอบคลุมการเรียก adapter ทั้งหมดที่เกิดขึ้นภายใน เช่น ระหว่างเช็กเอาต์ การจองสต็อก ตัวนับยอดขายใน PostgreSQL การเพิ่มจำนวนการใช้คูปอง และแถวคำสั่งซื้อจะ commit หรือ roll back ไปพร้อมกันทั้งหมด

การเปลี่ยนแปลงใน Redis อยู่นอกขอบเขตการ roll back ของ SQL แต่ตัวนับโควตาจะปรับแก้ตัวเองให้ถูกต้องในการขอสิทธิ์ครั้งถัดไป ดูเพิ่มเติมที่ [โควตาแฟลชเซล](../concept/flash-sales.md)

## Transactional Outbox (การแจ้งเตือน)

ผลข้างเคียง (side effects) ที่ควรเกิดขึ้น**หลัง commit เท่านั้น**จะใช้รูปแบบ outbox:

```mermaid
sequenceDiagram
  participant UC as Use case (ในธุรกรรม)
  participant OB as ตาราง outbox_events
  participant TX as PostgreSQL commit
  participant D as TransactionalOutboxDispatcher
  participant N as ตาราง notifications
  UC->>OB: INSERT เหตุการณ์ (ธุรกรรมเดียวกัน)
  UC->>TX: commit
  TX-->>D: transaction.on_commit
  D->>N: Celery task → INSERT การแจ้งเตือน
```

- หากธุรกรรมเกิด roll back แถวเหตุการณ์จะหายไปด้วย จึงไม่มีการแจ้งเตือน "ผี" ถูกส่งออกไป
- เมื่อ commit สำเร็จ งาน Celery ชื่อ `notifications.process_outbox_event` จะถูกเข้าคิว หากงานนั้นตกหล่น งาน `notifications.redeliver_outbox_events` จะมาค้นหาเหตุการณ์ที่บันทึกไว้ภายในราวหนึ่งนาที

หัวข้อ (topics) ที่ส่งออกในปัจจุบัน ได้แก่ `order.paid`, `sub_order.fulfillment_updated`, `dispute.resolved`, `inventory.low_stock` และการแจ้งเตือนสินค้ากลับมามีสต็อกจากการเชื่อมต่อ `inventory` → ผู้กดติดตามรายการโปรดใน `catalog`

## เมื่อต้องการแยกออกไปเป็น Microservice

port ต่างๆ ได้เตรียมรอยต่อไว้พร้อมแล้ว หากต้องการแยกโมดูลอย่าง `payouts` ออกไป สามารถทำได้ดังนี้:

1. เปลี่ยน `OrderPayoutAdapter` เป็นไคลเอนต์ HTTP หรือ message queue
2. ย้ายการส่งมอบ outbox ไปใช้ broker จริง
3. ย้ายตาราง `payout_*` ไปยังฐานข้อมูลของตัวเอง

แนวทางนี้จะต้องกำหนดนโยบายจัดการความล้มเหลวใหม่สำหรับการเรียกข้ามเครือข่ายและการ commit บางส่วน

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด และสามารถไล่ตาม fixture แบบหลายร้านค้าตั้งแต่การจองสต็อก การชำระเงิน จนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ภาพรวมโดเมน](../concept/domain-overview.md)

---

ก่อนหน้า · [โครงสร้างแบ็กเอนด์](../architecture/backend-structure.md) · ถัดไป · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)
