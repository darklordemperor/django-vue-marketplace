# สคีมาฐานข้อมูล PostgreSQL

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/postgresql.md)

## ข้อมูลส่วนใดต้องคงอยู่แม้ผู้ขายจะแก้ไขแคตตาล็อกสินค้าไปแล้ว?

คำสั่งซื้อเก่าต้องยังคงเก็บรุ่นสินค้าและราคาที่ผู้ซื้อเลือกไว้ รายการสินค้าในคำสั่งซื้อ (order lines) จึงเก็บค่าของตัวเองไว้โดยตรง ขณะที่ตัวระบุ (identifier) ทำหน้าที่อ้างอิงกลับไปยังสินค้าต้นทาง

[backend/shared_kernel/infrastructure/models.py · L19–25](../../../backend/shared_kernel/infrastructure/models.py#L19-L25)

```python
id = models.UUIDField(
    primary_key=True,
    default=uuid.uuid7,
    db_default=PostgresUUIDv7(),
    editable=False,
)
created_at = models.DateTimeField(auto_now_add=True)
```

โมเดลพื้นฐานรองรับ UUIDv7 ทั้งจากฝั่ง Python และค่าเริ่มต้นระดับฐานข้อมูล ตัวระบุมักเรียงตามเวลาที่สร้าง แต่ไม่ได้พิสูจน์ลำดับการชำระเงินหรือลำดับการคอมมิตธุรกรรม

[backend/apps/orders/infrastructure/persistence/models.py · L122–143](../../../backend/apps/orders/infrastructure/persistence/models.py#L122-L143)

```python
sku_id = models.UUIDField()
product_name = models.CharField(max_length=200)
sku_code = models.CharField(max_length=64)
variant_attributes = models.JSONField(default=dict, blank=True)
unit_price_satang = models.BigIntegerField()
quantity = models.PositiveIntegerField()
line_total_satang = models.BigIntegerField()
# Which flash-sale quota this line used, so cancelling can give it back
flash_sale_item_id = models.UUIDField(null=True, blank=True)

class Meta:
    db_table = "order_items"
    ordering = ("created_at",)
    constraints = [
        models.CheckConstraint(
            condition=models.Q(
                quantity__gt=0,
                unit_price_satang__gt=0,
                line_total_satang__gt=0,
            ),
            name="order_items_positive_values_check",
        ),
```

แต่ละรายการเก็บจำนวนและราคาเป็นจำนวนเต็ม โดยมี check constraint ระดับฐานข้อมูลช่วยป้องกันไม่ให้มีค่าที่ไม่เป็นบวก และการใช้รหัส SKU แบบฟิลด์ธรรมดาจะไม่ก่อให้เกิด cascade ข้ามโมดูล

## ความล้มเหลวและการกู้คืน

ควรตรวจสอบทั้งไฟล์ migrations และโมเดลปัจจุบัน [Catalog migration 0003](../../../backend/apps/catalog/migrations/0003_wishlistitemmodel_and_more.py) ติดตั้งส่วนขยาย trigram ก่อนสร้างดัชนีให้ชื่อสินค้า หากผู้ใช้ฐานข้อมูลไม่มีสิทธิ์ติดตั้งส่วนขยาย การตั้งค่าอาจติดขัดได้ และการตรวจสอบโมเดลเพียงอย่างเดียวไม่ได้ทดสอบการอัปเกรดบนข้อมูลที่มีอยู่จริง

## การตั้งค่าเซอร์วิส

อิมเมจ: `postgres:18-alpine` (คอนเทนเนอร์ `dvm-postgres18`, volume `dvm_pg18_data`) ไดรเวอร์: `psycopg[binary]` 3

## ฟีเจอร์ที่ใช้งานและเหตุผล

| ฟีเจอร์ | ตำแหน่งที่ใช้ | เหตุผล |
| :--- | :--- | :--- |
| Primary key แบบ UUIDv7 | `UUIDv7TimestampedModel` (`shared_kernel/infrastructure/models.py`) | รหัสที่ไม่ซ้ำกันทั่วโลกและเรียงตามเวลา ทำให้การแทรกข้อมูลจัดกลุ่มได้ดีและทำ keyset pagination โดยเรียงตาม `id` ได้ |
| `timestamptz` | `created_at` / `updated_at` ในโมเดลที่มีเวลาบันทึก | เก็บเวลาทั้งหมดเป็น UTC |
| `JSONB` + ดัชนี GIN | `product_skus.attributes` | คุณลักษณะรุ่นสินค้าที่ยืดหยุ่น (`{"color": "Slate", "switch": "Brown"}`) พร้อมตัวกรอง `@>` ที่ใช้ดัชนีได้ |
| `pg_trgm` | การค้นหาแคตตาล็อกและ autocomplete | ค้นหาที่ทนต่อการพิมพ์ผิดด้วย `TrigramWordSimilarity(term, "name") >= 0.35` (เช่น `keybord` → keyboard) |
| Full-text search (`tsvector`) | การค้นหาแคตตาล็อก | ค้นหาคำแบบจัดอันดับความเกี่ยวข้องทั้งชื่อและรายละเอียดสินค้า |
| `SELECT ... FOR UPDATE` | สต็อก คูปอง คำสั่งซื้อ ข้อพิพาท ยอดเงินรอโอน | เรียงลำดับการอัปเดตแถวที่เลือกไม่ให้ชนกัน |
| Check constraints | ยอดรวม จำนวน การใช้คูปอง | ฐานข้อมูลปฏิเสธค่าเงินหรือจำนวนที่ไม่ถูกต้องทันทีแม้โค้ดจะมีบั๊ก |
| Partial / composite unique constraints | Idempotency keys, หนึ่งร้านต่อหนึ่งคำสั่งซื้อย่อย, หนึ่งข้อพิพาทต่อหนึ่งคำสั่งซื้อย่อย | บังคับใช้กฎทางธุรกิจในระดับการจัดเก็บข้อมูล |
| Conditional aggregates | การวิเคราะห์ข้อมูลผู้ขายและแอดมิน | คิวรีเดียวคำนวณ KPI ได้หลายค่าด้วย `FILTER (WHERE ...)` |

## แผนผังตาราง

| โมดูล | ตาราง |
| :--- | :--- |
| accounts | `users`, `shipping_addresses` |
| vendors | `vendor_stores` |
| catalog | `categories`, `products`, `product_skus`, `product_images`, `wishlist_items`, `product_import_jobs`, `flash_sale_campaigns`, `flash_sale_items` |
| inventory | `stock_items`, `stock_movements`, `stock_reservations` |
| cart | `carts`, `cart_items` |
| orders | `orders`, `seller_sub_orders`, `order_items`, `coupons`, `dispute_tickets` |
| payments | `payment_transactions`, `gateway_refunds` |
| payouts | `payout_ledger_entries`, `payout_earnings_holds`, `payout_requests` |
| reviews | `product_reviews` |
| notifications | `outbox_events`, `notifications`, `notification_emails` |

Foreign key มีอยู่ **เฉพาะภายในโมดูลเดียวกันเท่านั้น** (เช่น `order_items → seller_sub_orders → orders`) การอ้างอิงไปยังแถวของโมดูลอื่นจะเก็บเป็น `UUIDField` ธรรมดา เช่น `seller_sub_orders.store_id` หรือ `order_items.sku_id`

## สคีมาคำสั่งซื้อหลัก

[เปิดแผนภาพ ERD คำสั่งซื้อ](../../architecture/database-erd.svg)

```mermaid
erDiagram
  orders ||--o{ seller_sub_orders : "แยกตามร้านค้า"
  seller_sub_orders ||--o{ order_items : "ประกอบด้วย"
  seller_sub_orders ||--o| dispute_tickets : "อาจมี"
  orders {
    uuid id PK
    string order_number UK
    uuid buyer_user_id
    string status
    bigint total_satang
    string idempotency_key
    timestamptz reservation_expires_at
  }
  seller_sub_orders {
    uuid id PK
    uuid order_id FK
    uuid store_id
    string fulfillment_status
    bigint subtotal_satang
    bigint discount_satang
  }
  order_items {
    uuid id PK
    uuid sub_order_id FK
    uuid sku_id
    bigint unit_price_satang
    int quantity
    bigint line_total_satang
  }
```

ข้อจำกัด (constraints) สำคัญใน `orders`:

- `orders_buyer_idempotency_uniq` — ค่าไม่ซ้ำบนคู่ `(buyer_user_id, idempotency_key)` เพื่อไม่ให้คำสั่งซื้อซ้ำของผู้ซื้อและคีย์เดิมคอมมิตได้
- `seller_sub_orders_order_store_uniq` — หนึ่งคำสั่งซื้อย่อยต่อหนึ่งร้านค้าในแต่ละคำสั่งซื้อ
- `orders_total_positive_check`, `order_items_positive_values_check` — จำนวนเงินต้องมากกว่าศูนย์เสมอ
- `coupons_used_within_limit_check` — `used_count <= max_uses`

## กลยุทธ์การจัดการการทำงานพร้อมกัน (Concurrency)

### การป้องกันการขายเกินสต็อก (Checkout)

1. ล็อกแถวใน `stock_items` ด้วย `SELECT ... FOR UPDATE` โดย **เรียงลำดับตาม SKU id** เพื่อลดโอกาสเกิด deadlock ระหว่างตะกร้าที่มีสินค้าซ้ำกัน
2. ตรวจสอบจำนวนคงเหลือ ย้ายไปเป็นยอดจอง และเขียนแถว `stock_reservations` ที่มีอายุ 15 นาทีพร้อมรายการบัญชี `stock_movements`
3. ตัดสต็อกจริงเมื่อชำระเงินสำเร็จ หรือคืนสต็อกเมื่อยกเลิกหรือหมดอายุ

### การป้องกันการถอนเงินเกินยอด (Payout)

`DjangoPayoutRepository` ล็อกแถวบัญชีของร้านค้าก่อนคำนวณยอดเงินที่ถอนได้ เพื่อจัดลำดับคำขอถอนเงินที่เข้ามาพร้อมกันกับข้อมูลที่มีอยู่

## ดัชนีที่ควรรู้จัก

| ดัชนี | วัตถุประสงค์ |
| :--- | :--- |
| `idx_orders_buyer_created` | ประวัติคำสั่งซื้อของผู้ซื้อ |
| `idx_orders_status_expires` | งานกวาดล้างคำสั่งซื้อที่หมดอายุค้นหาคำสั่งซื้อที่ยังไม่ชำระเงินและเกินกำหนดได้อย่างรวดเร็ว |
| `idx_sub_orders_store_status` | คิวการจัดส่งและข้อมูลวิเคราะห์ของผู้ขาย |
| `idx_dispute_buyer`, `idx_dispute_store`, `idx_dispute_status` | รายการข้อพิพาทแยกตามบทบาท |
| GIN บน `product_skus.attributes` | ตัวกรองคุณลักษณะแบบ JSONB |

## วินัยด้านจำนวนคิวรี

Endpoint แสดงรายการใช้ `select_related` และ `prefetch_related` โดยชุดทดสอบจะยืนยันจำนวนคิวรีที่คงที่ด้วย `django_assert_num_queries` (ตัวอย่างเช่น รายการแคตตาล็อกรันเพียง **6** คิวรีในชุดข้อมูลจำลองขนาดใหญ่)

## Migrations

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py migrate
```

## วิธีตรวจสอบ

จาก `backend/` บนฐานข้อมูลแบบใช้แล้วทิ้ง ให้รัน `uv run python manage.py showmigrations` และ `uv run python manage.py makemigrations --check --dry-run` ควรเห็นว่า migrations ทั้งหมดถูกนำไปใช้แล้วและไม่มีความคลาดเคลื่อนระหว่างโมเดลกับสคีมา

ที่เกี่ยวข้อง · [การตั้งค่า Timeout ของฐานข้อมูลและการตอบกลับเมื่อระบบไม่ว่าง](database-timeouts.md) · [การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน](backups.md)

---

ก่อนหน้า · [การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน](backups.md) · ถัดไป · [การตั้งค่า Timeout ของฐานข้อมูลและการตอบกลับเมื่อระบบไม่ว่าง](database-timeouts.md)
