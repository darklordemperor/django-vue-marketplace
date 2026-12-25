# ตลาดออนไลน์หลายร้านค้า (Django + Vue 3 Multi-Vendor Marketplace)

[English](README.md) · **ภาษาไทย**

ผู้ซื้อชำระเงินเพียงครั้งเดียว แต่ละร้านค้าจัดส่งพัสดุของตนเอง ได้รับเครดิตเมื่อส่งมอบสำเร็จ และสามารถตอบกลับคำขอคืนสินค้าได้ โปรเจกต์การเรียนรู้นี้รองรับทั้งระบบจำลองการชำระเงินและ Stripe โหมดทดสอบ พร้อมบันทึกบัญชีการจ่ายเงินให้ผู้ขายภายในระบบ

[![ตะกร้าที่มีกาน้ำร้อนและรองเท้าถูกแยกเป็นคำสั่งซื้อของสองร้านค้า](docs/concept/split-order.png)](docs/th/concepts.md)

[ตามรอยการซื้อ 1 รายการ](docs/th/concepts.md) · [เริ่มต้นใช้งานเร็ว](#เริ่มต้นใช้งานเร็ว) · [คู่มือการเรียนรู้](#คู่มือการเรียนรู้) · [เอกสาร REST API](docs/th/api/api-reference.md) · [บันทึกงาน (Task Log)](docs/TASK_LOG.md)

## แนวคิดของโปรเจกต์

| คำถาม | อ่านรายละเอียดได้ที่ |
| --- | --- |
| ใครจะได้สินค้าชิ้นสุดท้าย? | [การล็อกสต็อก](docs/th/concept/stock.md) และ [การจองสต็อก 15 นาที](docs/th/concept/expiry.md) |
| กดส่งซ้ำหลังเน็ตหลุดได้ไหม? | [คีย์กันสั่งซ้ำตอนชำระเงิน](docs/th/concept/retries.md) และ [การพยายามชำระเงิน](docs/th/concept/payments.md) |
| ทำไมร้านค้าได้รับเงินน้อยกว่าราคาขาย? | [คูปองส่วนลด](docs/th/concept/coupons.md), [ค่าคอมมิชชันและกระเป๋าเงิน](docs/th/concept/payouts.md) และ [การคืนสินค้าและข้อพิพาท](docs/th/concept/disputes.md) |

ลูกค้าสามารถค้นหา สั่งซื้อ และรีวิวสินค้าได้ ผู้ขายที่ได้รับอนุมัติจัดการสินค้าและการจัดส่งผ่าน Seller Studio เจ้าหน้าที่ (Staff) สามารถตรวจสอบมุมมองผู้ดูแลบางส่วนได้ ส่วนผู้ดูแลระบบแพลตฟอร์ม (Admin) สามารถอนุมัติร้านค้า ตัดสินข้อพิพาท และอนุมัติการถอนเงินได้

## โครงสร้างโครงสร้างพื้นฐาน (Infrastructure Topology)

[![เบราว์เซอร์และ Vite proxy เชื่อมต่อไปยัง Django, PostgreSQL และ Redis พร้อมกระบวนการ Celery](docs/architecture/system-overview.svg)](docs/architecture/system-overview.svg)

## โครงสร้างคลังโค้ด (Repository Structure)

| ตำแหน่ง | หน้าที่รับผิดชอบ |
| --- | --- |
| [frontend/src](frontend/src) | Vue 3.5, Pinia, Vue Router, TypeScript 5.8 และ Tailwind 4 โดยใช้ Vite 6 รันในเครื่อง |
| [backend/apps](backend/apps) | โมดูล Django 6.1 จำนวน 10 โมดูลในแอปเดียว โดย DRF view เรียก use case ผ่าน container |
| [backend/shared_kernel](backend/shared_kernel) | ข้อผิดพลาดกลาง, UUIDv7, endpoint ตรวจสุขภาพระบบ และตัวจัดการธุรกรรมฐานข้อมูล |
| [backend/config](backend/config) | การตั้งค่า เส้นทาง URL และคอนฟิก Celery |
| [compose.yaml](compose.yaml) | PostgreSQL 18 และ Redis 8 พร้อม volume ภายในเครื่อง |
| [compose.prod.yaml](compose.prod.yaml) | ชุดรันบนเซิร์ฟเวอร์ครบทุกบริการ: web, API, worker, Beat, backup และฐานข้อมูลทั้งสอง |
| [docs/th](docs/th/README.md) | คู่มือภาษาไทย แผนภาพ เอกสารอ้างอิง และรายการงาน |

การชำระเงิน (Checkout) ใช้ธุรกรรม PostgreSQL ร่วมกันข้ามโมดูล ขณะที่แคชและโควต้าบน Redis แยกต่างหาก Celery 5.7 ทำหน้าที่ส่งอีเมล ส่งคำขอคืนเงิน นำเข้าไฟล์ CSV ส่งการแจ้งเตือน ลบข้อมูลหมดอายุ และยกเลิกคำสั่งซื้อที่ยังไม่ชำระเงิน โดยในการตั้งค่าบนเครื่อง local งานเหล่านี้จะรันภายในเว็บโปรเซสเดียวกัน

## เริ่มต้นใช้งานเร็ว

ต้องมี Docker Compose v2, Python 3.14 พร้อม `uv` และ Node พร้อม `npm` (ทดสอบด้วย Node 24) เริ่มจากโค้ดชุดใหม่บนพอร์ตที่ว่างและ volume แยกต่างหาก อ่าน [การตั้งค่าสภาพแวดล้อมบนเครื่อง](docs/th/infrastructure/local-environment.md) ก่อนเริ่ม ตั้งค่าส่วนตัวสำหรับ `DJANGO_SECRET_KEY` และ `POSTGRES_PASSWORD` และจำกัด auto-login ไว้เฉพาะบัญชีทดลองเท่านั้น

```powershell
# รันจากรากของโปรเจกต์ใน PowerShell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# แก้ไขไฟล์ .env ให้เรียบร้อยก่อนทำต่อ
docker compose config -q
docker compose up -d --wait
Set-Location backend
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py runserver 8000
```

```powershell
# เปิดเทอร์มินัลที่สองจากรากของโปรเจกต์
Set-Location frontend
npm ci
npm run dev -- --host 127.0.0.1
```

เปิด [หน้าร้าน](http://127.0.0.1:5173/), [ตรวจสุขภาพฐานข้อมูล](http://127.0.0.1:8000/health/) หรือ [Swagger UI](http://127.0.0.1:8000/api/docs/) โดยไฟล์ [schema](backend/openapi.yaml) ครอบคลุม API แบบมีเวอร์ชัน พอร์ทัลผู้ดูแลฝั่ง frontend อยู่ที่พอร์ต 5173 ส่วน Django admin อยู่ที่พอร์ต 8000

**ข้อมูลทดลองสามารถล้างข้อมูลเดิมได้** คำสั่ง [seeder](backend/apps/catalog/management/commands/seed_demo_marketplace.py#L127-L139) สามารถล้างฐานข้อมูลที่มีข้อมูลอยู่บางส่วนและเคลียร์แคชได้แม้ไม่ได้ส่งแฟล็กรีเซ็ต จึงควรใช้เฉพาะกับบริการชั่วคราวสำหรับการทดลองเท่านั้น และหากต้องการทดสอบงานตั้งเวลา ให้รัน [worker และ Beat](docs/th/infrastructure/redis-and-celery.md) แยกอีกเทอร์มินัล

## ชุดคำสั่งตรวจสอบคุณภาพ

ใช้กับบริการทดสอบที่แยกต่างหาก ในโฟลเดอร์ `backend/` รัน `uv run ruff check .`, `uv run mypy .` และ `uv run pytest` ส่วนใน `frontend/` รัน `npm run check:architecture`, `npm run type-check`, `npm run test:unit` และ `npm run build` ดูรายละเอียดเพิ่มได้ที่ [การทดสอบและ Quality Gates](docs/th/development/testing-and-quality-gates.md) และ [ผลลัพธ์ที่บันทึกไว้](docs/TASK_LOG.md) โดย [GitHub Actions](.github/workflows/ci.yml) จะรันชุดตรวจสอบเดียวกันทุกครั้งที่ push

## คู่มือการเรียนรู้

เริ่มต้นจาก [คู่มือเดินเรื่องฝั่งธุรกิจ](docs/th/concepts.md) หรือเลือกเปิดหัวข้อเฉพาะด้านล่าง

| หมวดหมู่ | คู่มือ |
| --- | --- |
| ระบบตลาดออนไลน์ | [ภาพรวมโดเมน](docs/th/concept/domain-overview.md) · [ข้อมูลประจำตัวบัญชี](docs/th/concept/credentials.md) · [การเข้าสู่ระบบและต่ออายุโทเค็น](docs/th/concept/session.md) · [การอนุมัติร้านค้าและความเป็นเจ้าของ](docs/th/concept/vendor-approval.md) |
| ระบบตลาดออนไลน์ | [การค้นหาและคำแนะนำอัตโนมัติ](docs/th/concept/search.md) · [ตัวกรองคุณสมบัติสินค้า](docs/th/concept/filters.md) · [การแบ่งหน้าและโหลดด้วย Cursor](docs/th/concept/pagination.md) · [รูปภาพสินค้า](docs/th/concept/images.md) |
| ระบบตลาดออนไลน์ | [การแก้ไขสินค้า](docs/th/concept/product-editing.md) · [การนำเข้าสินค้าด้วย CSV](docs/th/concept/csv-import.md) · [รายการโปรดและการแจ้งเตือนสินค้าเข้า](docs/th/concept/wishlist.md) · [ตะกร้าผู้เยี่ยมชมและการรวมตะกร้า](docs/th/concept/cart.md) · [สมุดที่อยู่จัดส่ง](docs/th/concept/addresses.md) · [ข้อมูลร้านและค่าจัดส่ง](docs/th/concept/shipping.md) |
| ระบบตลาดออนไลน์ | [การชำระเงินแบบอะตอมมิก](docs/th/concept/checkout.md) · [คำขอสั่งซื้อซ้ำและ Idempotency](docs/th/concept/retries.md) · [การจองสต็อกและการล็อก](docs/th/concept/stock.md) · [คำขอพร้อมกันหลายรายการ](docs/th/concept/concurrency.md) · [การจัดสรรคูปองส่วนลด](docs/th/concept/coupons.md) |
| ระบบตลาดออนไลน์ | [โควต้าแฟลชเซล](docs/th/concept/flash-sales.md) · [การชำระเงินจำลองและ Stripe](docs/th/concept/payments.md) · [สถานะคำสั่งซื้อและการจัดส่ง](docs/th/concept/state-machines.md) · [การหมดอายุคำสั่งซื้อที่ยังไม่ชำระ](docs/th/concept/expiry.md) |
| ระบบตลาดออนไลน์ | [การยกเลิกและการคืนเงิน](docs/th/concept/refunds.md) · [รีวิวจากผู้ซื้อจริง](docs/th/concept/reviews.md) · [การคืนสินค้าและข้อพิพาท](docs/th/concept/disputes.md) · [ค่าคอมมิชชันและการจ่ายเงินผู้ขาย](docs/th/concept/payouts.md) |
| ระบบตลาดออนไลน์ | [การส่งการแจ้งเตือนผ่าน Outbox](docs/th/concept/inbox.md) · [อีเมลแจ้งเตือนคำสั่งซื้อ](docs/th/concept/order-emails.md) · [ข้อความที่ยังไม่อ่าน](docs/th/concept/notification-bell.md) · [การวิเคราะห์ข้อมูลตลาด](docs/th/concept/analytics.md) · [ประวัติการทำงานของแอดมิน](docs/th/concept/admin-history.md) |
| สถาปัตยกรรม | [Clean Architecture](docs/th/architecture/clean-architecture.md) · [โครงสร้าง Backend](docs/th/architecture/backend-structure.md) · [การสื่อสารข้ามโมดูล](docs/th/architecture/cross-module-communication.md) · [โครงสร้าง Frontend](docs/th/architecture/frontend-structure.md) |
| สถาปัตยกรรม | [การโหลดเส้นทางและ Route Guards](docs/th/architecture/navigation.md) · [การแสดงผลและการเข้าถึง (a11y)](docs/th/architecture/display.md) · [การเลือกด้วยคีย์บอร์ด](docs/th/architecture/keyboard.md) · [การเลื่อนโหลดไม่สิ้นสุด](docs/th/architecture/infinite-scroll.md) |
| สถาปัตยกรรม | [สถานะตะกร้าร่วมกัน](docs/th/architecture/cart-state.md) |
| API | [เอกสารอ้างอิง REST API](docs/th/api/api-reference.md) · [ความคลาดเคลื่อนของ Schema และ TypeScript](docs/th/api/contracts.md) · [ข้อผิดพลาด HTTP และการกู้คืน](docs/th/api/errors.md) |
| โครงสร้างพื้นฐาน | [ภาพรวมโครงสร้างพื้นฐาน](docs/th/infrastructure/infra-overview.md) · [การตรวจสุขภาพระบบและการวินิจฉัย](docs/th/infrastructure/health.md) · [สภาพแวดล้อมบนเครื่อง](docs/th/infrastructure/local-environment.md) · [การรันบนเซิร์ฟเวอร์จริง](docs/th/infrastructure/production.md) · [การสำรองข้อมูลและกู้คืนอัตโนมัติ](docs/th/infrastructure/backups.md) |
| โครงสร้างพื้นฐาน | [สคีมา PostgreSQL](docs/th/infrastructure/postgresql.md) · [การจำกัดเวลาฐานข้อมูลและ 503](docs/th/infrastructure/database-timeouts.md) · [ต้นทุนคิวรีหน้าแคตตาล็อก](docs/th/infrastructure/query-cost.md) · [Redis และ Celery](docs/th/infrastructure/redis-and-celery.md) · [การล้างข้อมูลอัตโนมัติรายคืน](docs/th/infrastructure/cleanup.md) · [แคชหมวดหมู่และตัวกรอง](docs/th/infrastructure/cache.md) |
| การพัฒนา | [การทดสอบและ Quality Gates](docs/th/development/testing-and-quality-gates.md) · [การทดสอบโหลดและความเร็ว](docs/th/development/load-testing.md) · [การเพิ่มฟีเจอร์ใหม่](docs/th/development/adding-a-feature.md) |

## ข้อจำกัดที่ทราบ

การชำระเงินด้วยบัตรรองรับเฉพาะโหมดทดสอบเท่านั้น การถอนเงินของผู้ขายเป็นเพียงการบันทึกโดยไม่มีการโอนเงินเข้าธนาคารจริง ค่าจัดส่งเป็นจำนวนเดียวต่อร้าน ไม่คิดตามน้ำหนักหรือระยะทาง และไม่เชื่อมกับระบบติดตามของบริษัทขนส่ง การสำรองข้อมูลรายวันที่ผ่านการทดสอบจะเก็บไว้บนเครื่องใน `BACKUP_DIR` โดยยังไม่มีการคัดลอกไปยังเครื่องอื่นอัตโนมัติและการกู้คืนย้อนเวลาระดับวินาที (PITR) ดูรายละเอียดเพิ่มเติมที่ [การตรวจสอบเชิงปฏิบัติการ](docs/th/concepts.md)
