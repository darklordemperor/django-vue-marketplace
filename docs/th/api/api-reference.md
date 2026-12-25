# อ้างอิง REST API

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · API · [English](../../api/api-reference.md)

## สัญญา (contract) ใดที่อธิบายปุ่มเช็กเอาต์?

ผู้พัฒนาฝั่งไคลเอนต์จำเป็นต้องรู้ฟิลด์ของคำขอและรูปแบบการตอบกลับสำหรับการสั่งซื้อ การตั้งค่า URL ทำหน้าที่กำหนดเส้นทางการเรียก และสคีมาที่สร้างขึ้นจะบันทึกรูปแบบสาธารณะเหล่านั้นไว้

```mermaid
flowchart TD
    A["ไคลเอนต์"] --> B["เส้นทางแบบมีเวอร์ชัน"] --> C["คำตอบจาก DRF"]
```

[backend/config/urls.py · L24–30](../../../backend/config/urls.py#L24-L30)

```python
path("api/v1/auth/", include("apps.accounts.presentation.urls")),
path("api/v1/vendors/", include("apps.vendors.presentation.urls")),
path("api/v1/catalog/", include("apps.catalog.presentation.urls")),
path("api/v1/inventory/", include("apps.inventory.presentation.urls")),
path("api/v1/cart/", include("apps.cart.presentation.urls")),
path("api/v1/orders/", include("apps.orders.presentation.urls")),
path("api/v1/payments/", include("apps.payments.presentation.urls")),
```

Django จะเติมคำนำหน้าให้กลุ่ม URL แต่ละชุดที่ include เข้ามา เมื่อใช้งานร่วมกับ base URL ของฝั่งฟรอนต์เอนด์ให้ต่อท้ายด้วยเส้นทางของโมดูลเพียงครั้งเดียว

[backend/tests/wave3/test_wave3_cursor_notifications_openapi.py · L128–133](../../../backend/tests/wave3/test_wave3_cursor_notifications_openapi.py#L128-L133)

```python
"""Task 10: Ensure backend/openapi.yaml stays strictly in sync with drf-spectacular."""
schema_path = Path(__file__).resolve().parent.parent.parent / "openapi.yaml"
assert schema_path.is_file(), "Run `manage.py spectacular --file openapi.yaml` first."
buf = StringIO()
call_command("spectacular", stdout=buf)
assert schema_path.read_text(encoding="utf-8").strip() == buf.getvalue().strip()
```

การทดสอบสัญญาจะเปรียบเทียบข้อความสคีมาที่สร้างสดกับไฟล์ snapshot ที่ติดตามไว้ในรีโป หากไฟล์ล้าสมัยการทดสอบจะไม่ผ่านแม้การยิงคำขอด้วยมือจะสำเร็จก็ตาม

## ความล้มเหลวและการกู้คืน

สคีมาที่ไม่เปลี่ยนแปลงไม่สามารถยืนยันสิทธิ์ตอนรันไทม์หรือพิสูจน์การแปลงข้อมูลทุกจุดได้ ควรใช้การทดสอบเฉพาะตามบทบาทเพื่อตรวจพฤติกรรม และเปรียบเทียบไฟล์ TypeScript ที่สร้างขึ้นแยกต่างหาก

## อ้างอิง

เส้นทางพื้นฐาน (Base path): `/api/v1` เอกสารแบบโต้ตอบ: http://127.0.0.1:8000/api/docs/ (Swagger UI) สคีมาสำหรับเครื่องอ่านอยู่ที่ `/api/schema/` และ [backend/openapi.yaml](../../../backend/openapi.yaml)

สคีมาที่ติดตามไว้มีเส้นทางแบบมีเวอร์ชันทั้งหมด 75 เส้นทาง รวม 84 operations พร้อมด้วย `GET /health/` ที่อยู่นอก API แบบมีเวอร์ชัน ตารางด้านล่างใช้ชื่อพารามิเตอร์แบบย่อเพื่อให้อ่านง่าย โดยเฉพาะ `/auth/access/admin/` ที่ต้องใช้สิทธิ์ platform admin แม้ว่า staff จะสามารถเปิดพอร์ทัลผู้ดูแลระบบได้ก็ตาม

## ข้อตกลงร่วมกัน (Conventions)

| หัวข้อ | กฎที่ใช้ |
| :--- | :--- |
| การยืนยันตัวตน | `Authorization: Bearer <access_token>` (JWT อายุ 30 นาที) รีเฟรชด้วย `POST /auth/refresh/` (อายุ 7 วัน, หมุนเวียนโทเคนใหม่ และขึ้นบัญชีดำโทเคนเก่า) |
| สิทธิ์เริ่มต้น | ต้องยืนยันตัวตน (Authenticated) โดย endpoint สาธารณะจะระบุว่า **Public** ด้านล่าง |
| จำนวนเงิน | จำนวนเต็มหน่วยสตางค์ (ฟิลด์ลงท้าย `*_satang`) |
| รหัส (IDs) | สตริง UUIDv7 |
| การตั้งชื่อฟิลด์ | ใช้ `snake_case` ในการรับส่งข้อมูล ส่วนฝั่งฟรอนต์เอนด์จะแปลงเป็น `camelCase` |
| Idempotency | การเช็กเอาต์และการชำระเงินรับพารามิเตอร์ `idempotency_key` |
| ข้อผิดพลาด | `{ "error": { "code", "message", "details" } }` พร้อมสถานะ 400/401/403/404/409/429/502 |
| รายการคำสั่งซื้อ | `?page=` และ `?page_size=` (ค่าเริ่มต้น 10, สูงสุด 50) ส่งกลับ `{ items, total_count, page, page_size, total_pages }` |
| Request id | ทุกคำตอบจะมีส่วนหัว `X-Request-ID` |

### การจำกัดอัตรา (Rate limits)

นับตามที่อยู่ IP หรือตามผู้ใช้เมื่อเข้าสู่ระบบแล้ว หากเกินขีดจำกัดจะตอบกลับด้วย 429 สามารถปรับค่าได้ผ่านตัวแปรสภาพแวดล้อม `THROTTLE_*`

| การกระทำ | ขีดจำกัด |
| :--- | :--- |
| เข้าสู่ระบบ (รวมถึง Django admin) | 20 ครั้งต่อนาที |
| สมัครสมาชิก | 20 ครั้งต่อชั่วโมง |
| รีเฟรชโทเคน | 120 ครั้งต่อนาที |
| ขอรีเซ็ตรหัสผ่าน | 10 ครั้งต่อชั่วโมง |
| เปลี่ยนรหัสผ่าน | 10 ครั้งต่อชั่วโมง |
| การส่งอีเมลบัญชีอื่นๆ | 60 ครั้งต่อชั่วโมง |
| พรีวิวคูปอง, ชำระเงิน | อย่างละ 30 ครั้งต่อนาที |

## accounts — `/auth/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| POST | `/auth/register/` | Public | สมัครสมาชิกผู้ซื้อและส่งคืนโทเคน |
| POST | `/auth/login/` | Public | เข้าสู่ระบบ ส่งคืน `user` และ `tokens.access_token` / `tokens.refresh_token` |
| POST | `/auth/refresh/` | Public | หมุนเวียนโทเคนชุดใหม่ |
| POST | `/auth/logout/` | Auth | ขึ้นบัญชีดำ refresh token |
| POST | `/auth/password-reset/` | Public | ส่งลิงก์รีเซ็ตรหัสผ่านทางอีเมล ตอบกลับ 202 เสมอเพื่อไม่เปิดเผยว่ามีบัญชีอยู่หรือไม่ |
| POST | `/auth/password-reset/confirm/` | Public | ตั้งรหัสผ่านใหม่ด้วยโทเคนจากลิงก์ |
| POST | `/auth/password/change/` | Auth | เปลี่ยนรหัสผ่าน ต้องใช้รหัสผ่านปัจจุบัน และส่งคืนโทเคนชุดใหม่ |
| POST | `/auth/email/verify/` | Public | ยืนยันอีเมลด้วยโทเคนจากลิงก์ |
| POST | `/auth/email/resend/` | Auth | ส่งลิงก์ยืนยันอีเมลอีกครั้ง |
| GET | `/auth/me/` | Auth | ข้อมูลผู้ใช้ปัจจุบัน |
| GET, POST | `/auth/addresses/` | Auth | แสดงรายการหรือสร้างที่อยู่จัดส่ง |
| PATCH, DELETE | `/auth/addresses/<id>/` | Auth | แก้ไขหรือลบที่อยู่ |
| GET | `/auth/access/seller/`, `/auth/access/admin/` | Role | ตรวจสอบสิทธิ์การเข้าถึงพอร์ทัล |

## vendors — `/vendors/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| POST | `/vendors/apply/` | Customer | ยื่นคำขอเปิดร้านค้า |
| GET | `/vendors/me/` | Auth | ข้อมูลร้านค้าของฉัน |
| PUT | `/vendors/me/` | Seller | แก้ไข[ชื่อ คำอธิบาย และค่าจัดส่ง](../concept/shipping.md) |
| GET | `/vendors/stores/<slug>/` | Public | โปรไฟล์ร้านค้าสาธารณะ (มีการแคช) |
| GET | `/vendors/admin/stores/` | Staff/Admin | รายการร้านค้าทั้งหมด |
| POST | `/vendors/admin/stores/<id>/review/` | Admin | อนุมัติหรือระงับร้านค้า |

## catalog — `/catalog/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/catalog/categories/` | Public | หมวดหมู่ที่เปิดใช้งาน (มีการแคช) |
| GET | `/catalog/facets/` | Public | ช่วงราคาและตัวกรองคุณลักษณะแบบ JSONB |
| GET | `/catalog/autocomplete/?q=` | Public | คำแนะนำการค้นหาที่รองรับการพิมพ์ผิด |
| GET | `/catalog/products/` | Public | ค้นหาแบบแบ่งหน้า offset (`q`, `category`, `store_slug`, `min_price_satang`, `max_price_satang`, `attr_<key>`, `ordering`) |
| GET | `/catalog/products/cursor/` | Public | การแบ่งหน้าแบบ keyset (cursor) สำหรับ infinite scroll |
| GET | `/catalog/products/<slug>/` | Public | รายละเอียดสินค้าพร้อม SKU รูปภาพ และสต็อกแบบเรียลไทม์ |
| GET | `/catalog/flash-sales/active/` | Public | ดีลแฟลชเซลที่กำลังดำเนินอยู่ |
| GET | `/catalog/wishlist/` | Auth | รายการโปรดของฉัน |
| POST, DELETE | `/catalog/wishlist/<product_id>/` | Auth | บันทึก/ลบ พร้อมตัวเลือกแจ้งเตือนเมื่อสินค้ากลับมามีสต็อก |
| POST | `/catalog/admin/categories/` | Admin | สร้างหมวดหมู่สินค้า |
| POST | `/catalog/admin/flash-sales/` | Admin | สร้างแคมเปญแฟลชเซล |
| GET, POST | `/catalog/seller/products/` | Seller | ดูรายการหรือสร้างสินค้าของร้านตนเอง |
| PATCH | `/catalog/seller/products/<id>/` | Seller | [แก้ไข](../concept/product-editing.md)ชื่อ คำอธิบาย หมวดหมู่ และราคา ต้องส่ง `version` ที่เปิดไว้ |
| PATCH | `/catalog/seller/products/<id>/status/` | Seller | เผยแพร่ / จัดเก็บเข้าคลัง |
| POST | `/catalog/seller/products/<id>/images/` | Seller | อัปโหลดรูปภาพ (multipart) ส่งรูปขนาดเล็กใน `thumbnail` ด้วยได้ |
| DELETE | `/catalog/seller/products/<id>/images/<image_id>/` | Seller | ลบรูปภาพ |
| GET, POST | `/catalog/seller/imports/` | Seller | งานนำเข้า CSV (multipart `file` หรือ JSON `csv_text`) งานที่สร้างใหม่อาจยังอยู่ในสถานะ `pending` จึงควรเรียกดูรายการอีกครั้งเพื่อตรวจสอบผลลัพธ์ |
| GET | `/catalog/seller/exports/products.csv` | Seller | ส่งออก CSV แบบสตรีมมิง |

## inventory — `/inventory/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/inventory/seller/items/` | Seller | สต็อกแยกตาม SKU |
| POST | `/inventory/seller/skus/<sku_id>/adjust/` | Seller | ปรับยอดสต็อก (ล็อกแถวข้อมูลและบันทึกความเคลื่อนไหว) |
| GET | `/inventory/seller/skus/<sku_id>/movements/` | Seller | บัญชีความเคลื่อนไหวสต็อก |

## cart — `/cart/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET, DELETE | `/cart/` | Auth | ดูหรือล้างตะกร้าสินค้า |
| PUT | `/cart/items/` | Auth | กำหนดจำนวนสินค้าต่อ SKU |
| DELETE | `/cart/items/<sku_id>/` | Auth | ลบ SKU ออกจากตะกร้า |
| POST | `/cart/merge/` | Auth | รวมตะกร้าผู้เยี่ยมชมหลังเข้าสู่ระบบ |
| POST | `/cart/preview/` | Public | คำนวณราคาตะกร้าผู้เยี่ยมชม |

## orders — `/orders/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| POST | `/orders/checkout/` | Customer | สั่งซื้อสินค้า (จองสต็อกและแยกคำสั่งซื้อย่อยตามร้านค้า) |
| POST | `/orders/coupons/preview/` | Customer | พรีวิวส่วนลดคูปอง |
| GET | `/orders/` | Customer | คำสั่งซื้อของฉันแบบแบ่งหน้า |
| GET | `/orders/<id>/` | Customer | รายละเอียดคำสั่งซื้อ |
| POST | `/orders/<id>/cancel/` | Customer | ยกเลิกคำสั่งซื้อที่ยังไม่ชำระเงิน |
| POST | `/orders/<id>/sub-orders/<sub_id>/cancel/` | Customer | ยกเลิกสินค้าเฉพาะของร้านใดร้านหนึ่ง รวมถึงรายการที่แพ็กแล้วหากช้าเกิน 5 วันหรือร้านถูกระงับ |
| POST | `/orders/<id>/sub-orders/<sub_id>/dispute/` | Customer | แจ้งปัญหา: ภายใน 7 วันหลังได้รับ หรือหลังอยู่ระหว่างขนส่งครบ 14 วัน |
| POST | `/orders/<id>/sub-orders/<sub_id>/confirm-receipt/` | Customer | ยืนยันว่าได้รับพัสดุเรียบร้อย และปล่อยเงินให้ผู้ขาย |
| GET | `/orders/disputes/` | Customer | ข้อพิพาทของฉัน |
| GET | `/orders/seller/sub-orders/` | Seller | คิวการจัดส่งแบบแบ่งหน้า |
| POST | `/orders/seller/sub-orders/<id>/fulfillment/` | Seller | อัปเดตสถานะ `packed` / `shipped` / `delivered` |
| GET | `/orders/seller/analytics/` | Seller | ตัวชี้วัด KPI ของร้านค้า |
| GET | `/orders/seller/exports/sub-orders.csv` | Seller | ส่งออก CSV แบบสตรีมมิง |
| GET | `/orders/seller/disputes/` | Seller | ข้อพิพาทของร้านค้าของฉัน |
| POST | `/orders/seller/disputes/<id>/respond/` | Seller | ตอบกลับข้อพิพาท |
| GET | `/orders/admin/analytics/` | Staff/Admin | ตัวชี้วัด KPI ของแพลตฟอร์ม |
| GET, POST | `/orders/admin/coupons/` | Admin | ดูรายการหรือสร้างคูปอง |
| POST | `/orders/admin/expire-overdue/` | Admin | สั่งกวาดล้างคำสั่งซื้อที่หมดอายุทันที |
| GET | `/orders/admin/disputes/` | Staff/Admin | ข้อพิพาททั้งหมด (`?status=`) |
| POST | `/orders/admin/disputes/<id>/resolve/` | Admin | ตัดสินข้อพิพาท `approve_refund` หรือ `reject` |

## payments — `/payments/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/payments/config/` | Public | ตรวจสอบว่าผู้ให้บริการชำระเงินรายใดเปิดใช้งานอยู่ |
| POST | `/payments/checkout/` | Customer | ชำระเงินจำลอง (`simulate_outcome`: `succeed` / `fail`, รองรับ idempotent) ตอบกลับ 403 เมื่อเปิดใช้ Stripe |
| POST | `/payments/checkout-sessions/` | Customer | เปิดหน้าชำระเงินด้วยบัตร ส่งคืน `redirect_url` |
| POST | `/payments/checkout-sessions/confirm/` | Customer | ตรวจสอบผลการชำระเงินหลังกลับมาจากหน้าชำระเงิน (`checkout_id`) |
| POST | `/payments/webhooks/stripe/` | Stripe signature | รับเหตุการณ์การชำระเงินจาก Stripe |
| GET | `/payments/orders/<order_id>/` | Customer | ประวัติการชำระเงิน |
| POST | `/payments/orders/<order_id>/refund/` | Customer | คืนเงินส่วนที่เหลือและคืนสต็อก ตอบกลับ 409 เมื่อมีพัสดุถูกจัดส่งออกไปแล้ว |

## payouts — `/payouts/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/payouts/seller/wallet/` | Seller | ยอดคงเหลือ (`held_satang` คือ[ยอดที่พักไว้](../concept/payouts.md)) รายการบัญชี และคำขอถอนเงิน |
| POST | `/payouts/seller/requests/` | Seller | ยื่นคำขอถอนเงิน |
| GET | `/payouts/admin/requests/` | Admin | คำขอถอนเงินทั้งหมด |
| POST | `/payouts/admin/requests/<id>/review/` | Admin | อนุมัติ (`approve`) หรือปฏิเสธ (`reject`) |

## reviews — `/reviews/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET, POST | `/reviews/products/<product_id>/` | Public GET / Customer POST | ดูรีวิวทั้งหมดหรือโพสต์รีวิวจากการสั่งซื้อที่ยืนยันแล้ว |

## notifications — `/notifications/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/notifications/` | Auth | ฟีดการแจ้งเตือน |
| POST | `/notifications/<id>/read/` | Auth | ทำเครื่องหมายว่าอ่านแล้วหนึ่งรายการ |
| POST | `/notifications/read-all/` | Auth | ทำเครื่องหมายว่าอ่านแล้วทั้งหมด |
| GET | `/notifications/stream/` | Auth | Server-sent events เมื่อมีข่าวใหม่ ตอบ `204` เมื่อเซิร์ฟเวอร์ส่งข่าวเองไม่ได้ |

## audit — `/audit/`

| เมธอด | เส้นทาง | สิทธิ์เข้าถึง | วัตถุประสงค์ |
| :--- | :--- | :--- | :--- |
| GET | `/audit/admin/entries/` | Admin | [ประวัติการทำงานของแอดมิน](../concept/admin-history.md) ใหม่สุดก่อน แบบแบ่งหน้า |

## การทำให้ฝั่งฟรอนต์เอนด์ตรงกันอยู่เสมอ

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run python manage.py spectacular --validate --file openapi.yaml
Set-Location ..\frontend
npm run generate:api-types   # writes src/core/api/openapi.generated.ts
npm run type-check
```

[การตรวจสอบสัญญา](contracts.md) ครอบคลุมเฉพาะ DTO ที่เลือกไว้และมีข้อจำกัด ควรเปรียบเทียบไฟล์ที่สร้างขึ้นแยกต่างหากด้วย

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3` ผลลัพธ์ควรผ่านทั้งหมด และควรตรวจดูการทดสอบย่อยสำหรับการต่อเนื่องของเคอร์เซอร์ การ roll back และความตรงกันของสคีมา

ที่เกี่ยวข้อง · [ความคลาดเคลื่อนของสคีมาและ TypeScript](../api/contracts.md)

---

ก่อนหน้า · [การเลือกด้วยคีย์บอร์ด](../architecture/keyboard.md) · ถัดไป · [ความคลาดเคลื่อนของสคีมาและ TypeScript](../api/contracts.md)
