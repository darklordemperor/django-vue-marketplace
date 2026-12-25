# Redis และ Celery

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/redis-and-celery.md)

## นอกจากช่วยให้เปิดดูเว็บเร็วขึ้นแล้ว มีอะไรอีกบ้างที่พึ่งพา Redis?

ร้านค้าอาจแสดงตัวกรองที่ล้าสมัยในขณะที่เวิร์กเกอร์กำลังรองานในคิว ค่าในแคช ตัวนับโควตาการขาย และข้อความของ Celery ใช้ตำแหน่ง Redis เดียวกันที่กำหนดไว้

[backend/config/settings/base.py · L206–217](../../../backend/config/settings/base.py#L206-L217)

```python
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6380/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
```

ตำแหน่งของแคชยังถูกใช้เป็น URL ของ broker และที่เก็บผลลัพธ์ด้วย การล้างแคชแบบเหมารวมอาจลบงานที่ไม่เกี่ยวข้องทิ้งไปได้ ดังนั้นควรแยกข้อมูลเดโมแบบใช้แล้วทิ้งไว้บนเซอร์วิสที่แยกต่างหาก

[backend/config/settings/test.py · L17–24](../../../backend/config/settings/test.py#L17-L24)

```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dvm-test-cache",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
```

ชุดทดสอบจะแทนที่แคชและนโยบายการรันงาน การส่ง ping ไปยัง Redis แยกต่างหากช่วยยืนยันได้แค่การเชื่อมต่อเท่านั้น การที่ชุดทดสอบผ่านไม่สามารถพิสูจน์การส่งงานเข้าเวิร์กเกอร์หรือพฤติกรรมของตัวนับแบบกระจายได้

## ความล้มเหลวและการกู้คืน

ข้อผิดพลาดจาก Redis อาจส่งต่อทะลุการอ่านใน repository และการจองโควตา ไม่มีกลไก fallback ทั่วไปหรือ circuit breaker ในส่วนนี้ ต้องตรวจสอบการเชื่อมต่อและตัวประมวลผลงานแยกกัน และหลีกเลี่ยงการล้าง Redis ที่ใช้ร่วมกันระหว่างการวินิจฉัยปัญหา

## การตั้งค่าเซอร์วิส

อิมเมจ: `redis:8-alpine` (คอนเทนเนอร์ `dvm-redis8`, volume `dvm_redis8_data`) ฐานข้อมูล Redis เพียงหนึ่งตัว (`REDIS_URL` ค่าเริ่มต้น `redis://127.0.0.1:6380/0`) ทำหน้าที่สามอย่าง ได้แก่ แคชของ Django, broker ของ Celery และ result backend ของ Celery

## แคช (Read-through แบบมีเวอร์ชันผ่าน `FreshCache`)

ใช้ `django.core.cache.backends.redis.RedisCache` ที่มีมากับ Django ภายใต้ [FreshCache](cache.md) การทำแคชอยู่เฉพาะใน repository ฝั่ง `infrastructure/` เท่านั้น ทำให้ use case ไม่จำเป็นต้องรู้ว่ามีแคชอยู่

| คำนำหน้า (Prefix) | TTL | เจ้าของ | อัปเดตเวอร์ชันหลังคอมมิตเมื่อ |
| :--- | :--- | :--- | :--- |
| `catalog:active_categories:v2:` | 300 วินาที | `DjangoCatalogRepository` | มีการสร้างหมวดหมู่ใหม่ |
| `catalog:facets:v2:` | 180 วินาที | `DjangoCatalogRepository` | สินค้าในหมวดหมู่นั้นเปลี่ยนแปลง |
| `vendors:public_store:v2:` | 300 วินาที | `DjangoVendorRepository` | ร้านค้าได้รับการตรวจสอบหรืออัปเดต |

ซูโดโค้ดตัวอย่างสำหรับกรณีไม่พบข้อมูลในแคช (cache miss):

```python
cached = cache.get(key)
if cached is not None:
    return cached
value = load_from_postgres()
cache.set(key, value, timeout=TTL)
return value
```

## ประตูตรวจสอบโควตาแฟลชเซล (Flash-sale quota gate)

ไฟล์: `apps/catalog/infrastructure/adapters/flash_sale_gate.py` (`RedisFlashSaleQuotaGate`, อิมพลีเมนต์ `FlashSaleQuotaGatePort`)

แฟลชเซลอาจมีคำขอชำระเงินเข้ามาพร้อมกันจำนวนมาก use case จะเพิ่มค่าบนแถว PostgreSQL ที่ถูกล็อกก่อนแล้วจึงตรวจสอบกับตัวนับใน Redis

```mermaid
sequenceDiagram
  participant UC as ClaimFlashSaleQuotaUseCase
  participant DB as flash_sale_items (FOR UPDATE)
  participant R as ตัวนับ Redis
  UC->>DB: ล็อกรายการ ตรวจขีดจำกัด และบันทึก sold_count ที่เพิ่มขึ้น
  UC->>R: cache.add(key, ค่าก่อนหน้า) แล้ว cache.incr(key, qty)
  alt ยอดรวมใหม่ <= quota_limit
    R-->>UC: อนุญาต
    UC->>UC: ดำเนินการชำระเงินต่อก่อน SQL คอมมิต
  else เกินโควตา
    R-->>UC: เกินขีดจำกัด
    UC->>R: cache.decr(key, qty)
    UC-->>UC: ยก ConflictDomainError → HTTP 409
  end
```

- `cache.add` จะเติมค่าเริ่มต้นจากฐานข้อมูลก็ต่อเมื่อคีย์นั้นยังไม่มีอยู่ (TTL 86,400 วินาที)
- การเพิ่มค่าใน Redis แยกออกจากธุรกรรม SQL หากผลลัพธ์เกินขีดจำกัดจะลดค่ากลับคืน แต่หากธุรกรรม SQL rollback ภายหลัง ตัวนับอาจเดินนำหน้าได้ การจองครั้งถัดไปที่จะถูกปฏิเสธจะเทียบค่ากับแถวที่ถูกล็อกแล้วปรับแก้ให้ตรงกัน

## Celery

จุดเริ่มต้น: `config/celery.py`

```python
app = Celery("marketplace")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
```

ใช้การซีเรียลไลซ์แบบ JSON เท่านั้น (`CELERY_ACCEPT_CONTENT = ["json"]`) งานต่าง ๆ เป็นตัวหุ้มบาง ๆ ที่เรียก use case จาก container เพื่อให้ตรรกะเดียวกันทำงานได้ทั้งจาก management command และชุดทดสอบ

### งานที่ลงทะเบียนไว้

| ชื่องาน | ไฟล์ | วัตถุประสงค์ |
| :--- | :--- | :--- |
| `orders.expire_overdue_orders` | `apps/orders/infrastructure/tasks.py` | ยกเลิกคำสั่งซื้อที่ยังไม่ชำระเงินเกินเวลา `reservation_expires_at` และคืนสต็อก (ครั้งละ 100 รายการ) |
| `notifications.process_outbox_event` | `apps/notifications/infrastructure/tasks.py` | แปลง outbox event เป็นแถวแจ้งเตือน (และแถวอีเมลถ้ามี) |
| `notifications.redeliver_outbox_events` | `apps/notifications/infrastructure/tasks.py` | ส่งซ้ำอีเวนต์ที่ความพยายามแรกตกหล่น สูงสุด 5 ครั้ง |
| `notifications.send_notification_email`, `notifications.retry_unsent_emails` | `apps/notifications/infrastructure/tasks.py` | ส่งอีเมลคำสั่งซื้อที่บันทึกไว้พร้อม exponential backoff และลองส่งใหม่เมื่อถึงกำหนด |
| `notifications.delete_old_outbox_events` | `apps/notifications/infrastructure/tasks.py` | ทำความสะอาดเป็นชุดรายคืนสำหรับ outbox events ที่ประมวลผลแล้วและเก่ากว่า 30 วัน |
| `catalog.process_csv_import_job` | `apps/catalog/tasks.py` | นำเข้างาน CSV ที่บันทึกไว้ทีละแถวและสามารถทำต่อจากจุดเดิมได้ |
| `catalog.requeue_stalled_csv_imports` | `apps/catalog/tasks.py` | ส่งงานนำเข้าที่หยุดค้างกลับเข้าคิวอีกครั้ง |
| `accounts.send_verification_email`, `accounts.send_password_reset_email` | `apps/accounts/infrastructure/tasks.py` | อีเมลเกี่ยวกับบัญชีผู้ใช้พร้อมการลองส่งใหม่ |
| `accounts.delete_expired_sign_ins` | `apps/accounts/infrastructure/tasks.py` | ทำความสะอาดเป็นชุดรายคืนสำหรับ JWT token และเซสชัน Django ที่หมดอายุ |
| `payments.send_gateway_refund`, `payments.retry_unsent_refunds` | `apps/payments/infrastructure/tasks.py` | ส่งคำขอคืนเงินที่บันทึกไว้ไปยัง Stripe และลองส่งใหม่หากไม่สำเร็จ |

### ตารางเวลา Beat (`CELERY_BEAT_SCHEDULE`)

| รายการ | งาน | ตารางเวลา |
| :--- | :--- | :--- |
| `expire-overdue-unpaid-orders-every-60s` | `orders.expire_overdue_orders` | ทุก 60 วินาที |
| `redeliver-outbox-events-every-60s` | `notifications.redeliver_outbox_events` | ทุก 60 วินาที |
| `retry-unsent-refunds-every-60s` | `payments.retry_unsent_refunds` | ทุก 60 วินาที |
| `requeue-stalled-csv-imports-every-60s` | `catalog.requeue_stalled_csv_imports` | ทุก 60 วินาที |
| `retry-unsent-emails-every-60s` | `notifications.retry_unsent_emails` | ทุก 60 วินาที |
| `delete-expired-sign-ins-nightly` | `accounts.delete_expired_sign_ins` | ทุกวัน 20:10 UTC (03:10 ICT) |
| `delete-old-outbox-events-nightly` | `notifications.delete_old_outbox_events` | ทุกวัน 20:20 UTC (03:20 ICT) |

งานจะออกจากคิวเมื่อทำเสร็จแล้วเท่านั้น ดังนั้นหากเวิร์กเกอร์ล่มงานจะไม่สูญหาย แต่อาจถูกรันซ้ำได้ ซึ่งทุกงานถูกออกแบบให้รันซ้ำได้อย่างปลอดภัย

### วิธีรัน

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run celery -A config worker -l info --pool=solo   # --pool=solo is the local Windows example
# Separate terminal in backend/
uv run celery -A config beat -l info
```

การตั้งค่าบนเครื่องพัฒนาจะรันงานภายในโปรเซสเว็บทันที ดังนั้นจึงมีแค่งานกวาดล้างตามเวลาที่ต้องใช้สองคำสั่งนี้ ให้ตั้ง `CELERY_TASK_ALWAYS_EAGER=false` เพื่อส่งงานไปยังเวิร์กเกอร์เหมือนบน [Production](production.md) หากไม่มี Beat งานหมดอายุตามเวลาจะหยุดนิ่ง แต่สามารถสั่งรันเองได้ด้วย `uv run python manage.py expire_overdue_orders` หรือปุ่มสั่งหมดอายุในหน้าแอดมิน

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase4` ควรผ่านทั้งหมด จากนั้นเปรียบเทียบการตรวจสอบด้านแคช การหมดอายุ การวิเคราะห์ข้อมูล และสเกลกับสาขาที่เกี่ยวข้องด้านบน

ที่เกี่ยวข้อง · [การเก็บรักษาข้อมูลและการทำความสะอาดเป็นชุดรายคืน](cleanup.md) · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)

---

ก่อนหน้า · [ต้นทุนคิวรีของแคตตาล็อก](query-cost.md) · ถัดไป · [การเก็บรักษาข้อมูลและการทำความสะอาดเป็นชุดรายคืน](cleanup.md)
