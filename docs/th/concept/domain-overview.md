# ภาพรวมโดเมน

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/domain-overview.md) · Marketplace

## ทำไมใบเสร็จใบเดียวจึงกลายเป็นพัสดุสองกล่อง?

มะลิซื้อกาน้ำร้อนและรองเท้าจากคนละร้านค้า SKU คือตัวระบุตัวเลือกสินค้าหนึ่งรายการที่พร้อมขาย ผู้ซื้อจะเห็นเป็นคำสั่งซื้อเดียว ในขณะที่แต่ละร้านค้าจะได้รับรายการงานของตนเองแยกกัน

[backend/apps/orders/application/use_cases/place_order.py · L110–127](../../../backend/apps/orders/application/use_cases/place_order.py#L110-L127)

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

ลูปขั้นตอนเช็กเอาต์ใช้รหัสร้านค้าในการรวบรวมรายการสินค้า ตัวเลือกสินค้าสองรายการจากร้านเดียวกันจะถูกจัดรวมไว้ด้วยกัน

[backend/apps/orders/infrastructure/persistence/models.py · L99–102](../../../backend/apps/orders/infrastructure/persistence/models.py#L99-L102)

```python
models.UniqueConstraint(
    fields=["order", "store_id"],
    name="seller_sub_orders_order_store_uniq",
),
```

ฐานข้อมูลบังคับการจัดกลุ่มนี้ในคำสั่งซื้อเดียว ส่วนคำสั่งซื้อคนละรายการสามารถมีร้านค้าเดิมซ้ำได้

## ความล้มเหลวและการกู้คืน

หากตัวเลือกสินค้าที่พร้อมขายหายไปแม้แต่รายการเดียว ระบบจะระงับการสั่งซื้อทั้งหมดก่อนที่จะบันทึกการแยกคำสั่งซื้อ ให้รีเฟรชตะกร้าเพื่อตรวจสอบว่าสินค้าใดไม่พร้อมจำหน่าย

## ระบบนี้คืออะไร

**ตลาดสินค้าหลายผู้ขาย (Multi-vendor marketplace)**: ผู้ขายอิสระจำนวนมากลงขายสินค้าบนแพลตฟอร์มเดียว ผู้ซื้อเช็กเอาต์จากตะกร้าเดียวที่มีสินค้าจากหลายร้านค้า และแพลตฟอร์มจะหักค่าคอมมิชชันก่อนโอนเงินให้ผู้ขาย

โดเมนนี้ถูกเลือกมาเป็นโปรเจกต์สำหรับการเรียนรู้ เพราะได้ฝึกแนวคิดทั้งฝั่งแบ็กเอนด์และฟรอนต์เอนด์ไปพร้อมกัน ได้แก่ การยืนยันตัวตนและบทบาทผู้ใช้, การแยกข้อมูลผู้เช่า (tenant isolation — ผู้ขายเห็นเฉพาะร้านของตนเอง), การจัดการเรื่องเงิน, การจัดการสต็อกพร้อมกันหลายคำขอ (stock concurrency), สเตตแมชชีนหลายขั้นตอน, งานเบื้องหลัง และการแคช

## ผู้ใช้งานและบทบาท (Actors and roles)

value object `UserRole` (`backend/apps/accounts/domain/value_objects.py`) กำหนดบทบาทไว้ 4 บทบาท โดยมีคลาสสิทธิ์ของ DRF ใน `apps/accounts/presentation/permissions.py` จับคู่กับแต่ละบทบาท

| บทบาท | คลาสสิทธิ์ | หน้าที่ที่ทำได้ | พอร์ทัลฝั่งฟรอนต์เอนด์ |
| :--- | :--- | :--- | :--- |
| `customer` | `IsCustomer` | เลือกดูสินค้า, จัดการตะกร้า, เช็กเอาต์, ชำระเงิน, รีวิว, รายการโปรด, เปิดข้อพิพาท | `/` หน้าร้าน, `/orders`, `/wishlist` |
| `seller` | `IsSeller` | จัดการสินค้าในร้านตนเอง, SKU, สต็อก, การจัดส่ง, กระเป๋าเงิน, นำเข้า/ส่งออก CSV, ตอบข้อพิพาท | `/seller` |
| `staff` | `IsStaffOrAdmin` | ตรวจสอบดูแลแพลตฟอร์มและดูข้อมูลวิเคราะห์แบบอ่านอย่างเดียว | `/admin` |
| `admin` | `IsPlatformAdmin` | อนุมัติร้านค้า, จัดการหมวดหมู่และคูปอง, อนุมัติการถอนเงิน, ตัดสินข้อพิพาท, สร้างแฟลชเซล | `/admin` |

ลูกค้าจะกลายเป็นผู้ขายได้โดยการยื่นสมัครเปิดร้าน (`/seller/apply`) เมื่อผู้ดูแลระบบอนุมัติร้านค้า บทบาทของผู้ใช้จะถูกเลื่อนขั้นเป็นผู้ขาย

## ขอบเขตบริบท (Bounded contexts / โมดูล)

แต่ละขอบเขตบริบทคือ Django app ภายใต้ `backend/apps/` และเป็นเจ้าของตารางฐานข้อมูลของตนเอง ไม่มีโมดูลใดอ่านตารางของโมดูลอื่นโดยตรง ดูเพิ่มเติมที่ [cross-module-communication.md](../architecture/cross-module-communication.md)

| โมดูล | ตารางที่เป็นเจ้าของ | แนวคิดหลัก |
| :--- | :--- | :--- |
| `accounts` | `users`, `shipping_addresses` | การสมัครสมาชิก, การเข้าสู่ระบบ/รีเฟรช/ออกจากระบบด้วย JWT, การรีเซ็ตรหัสผ่าน, การยืนยันอีเมล, บทบาทผู้ใช้, สมุดที่อยู่ |
| `vendors` | `vendor_stores` | การสมัครเปิดร้าน, การอนุมัติ/ระงับร้าน, หน้าร้านค้าสาธารณะ, ค่าจัดส่ง |
| `catalog` | `categories`, `products`, `product_skus`, `product_images`, `wishlist_items`, `product_import_jobs`, `flash_sale_campaigns`, `flash_sale_items` | สินค้าที่มีตัวเลือก SKU แบบ JSONB, การค้นหา, ตัวกรองแบบ facets, การเติมคำอัตโนมัติ, รายการโปรด, การนำเข้า CSV, แฟลชเซล |
| `inventory` | `stock_items`, `stock_movements`, `stock_reservations` | สต็อกพร้อมขาย/สต็อกที่จองไว้, ประวัติการเคลื่อนไหวสต็อก, การจองแบบมีอายุ (TTL) |
| `cart` | `carts`, `cart_items` | ตะกร้าฝั่งเซิร์ฟเวอร์, การรวมตะกร้าผู้เยี่ยมชมเมื่อเข้าสู่ระบบ |
| `orders` | `orders`, `seller_sub_orders`, `order_items`, `coupons`, `dispute_tickets` | เช็กเอาต์, การแยกคำสั่งซื้อตามร้านค้า, การจัดส่งสินค้า, คูปอง, ข้อพิพาท RMA, ข้อมูลวิเคราะห์ |
| `payments` | `payment_transactions`, `gateway_refunds` | การชำระเงินจำลองหรือ Stripe test mode, การชำระเงินแบบ idempotent, การคืนเงินเต็มจำนวนและบางส่วน |
| `payouts` | `payout_ledger_entries`, `payout_earnings_holds`, `payout_requests` | ค่าคอมมิชชัน 5%, กระเป๋าเงินผู้ขาย, การพักเงิน 7 วัน, คำขอถอนเงิน, การเรียกคืนเงินจากบัญชีเมื่อมีการคืนเงินลูกค้า |
| `reviews` | `product_reviews` | รีวิวจากผู้ที่ซื้อสินค้าจริง |
| `notifications` | `outbox_events`, `notifications` | Transactional outbox และฟีดการแจ้งเตือนภายในแอป |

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

ลูกศรหมายถึง "เรียกใช้งานชั้น application ของ" ผ่านพอร์ต โดยจะไม่เข้าถึงตารางฐานข้อมูลของกันและกันโดยตรง

## เส้นทางหลักของผู้ใช้ (Main user journeys)

### 1. การรับผู้ขายเข้าสู่ระบบ
1. ลูกค้ายื่นสมัครเปิดร้าน (`POST /api/v1/vendors/apply/`) สถานะร้านจะเป็น `pending`
2. ผู้ดูแลระบบอนุมัติ (`POST /api/v1/vendors/admin/stores/<id>/review/`) ร้านค้าจะเปลี่ยนเป็น `approved` และบทบาทของผู้ใช้จะเปลี่ยนเป็น `seller`
3. ผู้ขายสร้างสินค้าพร้อม SKU ตั้งแต่หนึ่งรายการขึ้นไป โดยระบุราคาและสต็อกเริ่มต้น หรือนำเข้าจำนวนมากจากไฟล์ CSV

### 2. การเช็กเอาต์หลายผู้ขาย
1. ผู้ซื้อเพิ่ม SKU จากหลายร้านค้าลงในตะกร้า
2. การเช็กเอาต์ (`POST /api/v1/orders/checkout/`) ทำงานภายใน **หนึ่ง database transaction**:
   - อ่านตะกร้าและ SKU ที่พร้อมขายในขณะนั้น (ใช้ราคาแฟลชเซลหากกำลังเปิดใช้งาน),
   - ล็อกแถว `stock_items` ตามลำดับที่เรียงไว้และสร้างการจองอายุ 15 นาที,
   - ขอใช้โควตาแฟลชเซลหากเกี่ยวข้อง,
   - ใช้คูปองและแบ่งส่วนลดกระจายไปยังแต่ละร้านค้าให้ลงตัวระดับสตางค์,
   - สร้าง `Order` หลักหนึ่งรายการ และ `SellerSubOrder` หนึ่งรายการต่อร้านค้า,
   - ล้างตะกร้าสินค้า
3. สำหรับผู้ซื้อรายนั้น การส่งคำขอซ้ำที่ใช้ `idempotency_key` เดิมหลังจากทำรายการเสร็จแล้วจะคืนคำสั่งซื้อเดิมแทนการสร้างซ้ำ

### 3. การชำระเงินและการจัดส่ง
1. ผู้ซื้อชำระเงิน (`POST /api/v1/payments/checkout/`) เมื่อสำเร็จ การจองสต็อกจะถูกยืนยันถาวร และคำสั่งซื้อย่อยทุกรายการจะเปลี่ยนสถานะเป็น `processing`
2. ผู้ขายแต่ละรายดำเนินการต่อเฉพาะคำสั่งซื้อย่อยของร้านตนเอง: `packed` → `shipped` (พร้อมเลขพัสดุ) → `delivered`
3. เมื่อเปลี่ยนเป็น `delivered` โมดูล `payouts` จะบันทึกยอดขายและค่าธรรมเนียมแพลตฟอร์ม 5% ลงในบัญชีแยกประเภทของผู้ขาย
4. คำสั่งซื้อที่ยังไม่ชำระเงินเกินกำหนดเวลาจองจะเข้าเกณฑ์ให้ worker ปล่อยสต็อกคืน โดย Beat จะคิวรอบกวาดล้างทุก 60 วินาทีเมื่อทำงานอยู่

### 4. หลังการจัดส่ง
- ผู้ซื้อสามารถเขียน **รีวิวจากผู้ซื้อจริง (verified-purchase review)** ได้
- ผู้ซื้อสามารถเปิด **ข้อพิพาท RMA** สำหรับพัสดุที่จัดส่งแล้ว ผู้ขายเข้ามาตอบ และผู้ดูแลระบบตัดสินอนุมัติคืนเงิน (คืนสต็อก, คืนเงินบางส่วน, หักบัญชีคืนจากผู้ขาย) หรือปฏิเสธคำขอ

### 5. การถอนเงินของผู้ขาย
- ผู้ขายยื่นคำขอถอนเงินได้ไม่เกินยอดคงเหลือที่ใช้ได้ การตรวจสอบยอดเงินทำงานภายใต้ row lock เพื่อเรียงลำดับคำขอที่แข่งกันเทียบกับรายการบัญชีที่มีอยู่
- ผู้ดูแลระบบอนุมัติ (หักยอดในบัญชีแยกประเภท, สถานะ `paid`) หรือปฏิเสธคำขอ

## กฎเกณฑ์ด้านการเงิน

- จำนวนเงินทั้งหมดเก็บเป็น **จำนวนเต็มหน่วยสตางค์** (`1 THB = 100 satang`) ในฟิลด์ `BigIntegerField` ส่วนการนำเข้าราคาจาก CSV จะแปลงเป็น float แล้วปัดเศษก่อนบันทึก
- ค่าคอมมิชชันคือ `500` basis points (5%) และคำนวณใน `apps/payouts/domain/entities.py`
- ส่วนลดจากคูปองจะถูกแบ่งกระจายไปยังคำสั่งซื้อย่อยเพื่อให้ผลรวมของทุกส่วนเท่ากับส่วนลดรวมอย่างแม่นยำ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase3` ผลลัพธ์ควรผ่านทั้งหมด จากนั้นลองไล่ดูฟิกซ์เจอร์แบบหลายผู้ขายตั้งแต่การจองสต็อก การชำระเงิน ไปจนถึงการคืนเงิน

ที่เกี่ยวข้อง · [ตัวกรองตัวเลือกสินค้า](../concept/filters.md)

---

ก่อนหน้า · [ดัชนีเส้นทางการเรียนรู้](../concepts.md) · ถัดไป · [Clean architecture](../architecture/clean-architecture.md)
