# การทดสอบและเกณฑ์คุณภาพ

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · การพัฒนา · [English](../../development/testing-and-quality-gates.md)

## ชุดทดสอบที่ผ่านทั้งหมดพิสูจน์อะไรได้บ้าง?

ผู้รีวิวอาจต้องการรู้ว่าผลทดสอบสีเขียวพิสูจน์ได้หรือไม่ว่า Redis ประมวลผลแฟลชเซลจริง ให้เริ่มจากการแยกตัวแทนทดสอบ (substitutes) ออกจากส่วนประกอบจริง (live dependencies)

```mermaid
flowchart TD
    A["เซอร์วิสที่แยกต่างหาก"] --> B["การตรวจสอบแบ็กเอนด์และ UI"] --> C["การทดสอบเส้นทางผู้ใช้บนเบราว์เซอร์"]
```

[backend/config/settings/test.py · L14–24](../../../backend/config/settings/test.py#L14-L24)

```python
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "dvm-test-cache",
    }
}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
```

ตัวแฮชรหัสผ่านแบบเร็วและแคชในหน่วยความจำคือตัวแทนที่ใช้ในการทดสอบ ส่วนโหมด eager ของ Celery จะรันงานทันทีในโปรเซสผู้เรียกใช้ ทั้งนี้ยังคงต้องใช้ PostgreSQL จริง

[backend/tests/phase4/test_phase4_expiry_cache_and_analytics.py · L19–22](../../../backend/tests/phase4/test_phase4_expiry_cache_and_analytics.py#L19-L22)

```python
def test_live_redis8_container_ping() -> None:
    """Verify the configured Redis 8 broker/cache container responds to PING."""
    client = redis.Redis.from_url(settings.REDIS_URL)
    assert client.ping() is True
```

การทดสอบการเชื่อมต่อ Redis สร้างไคลเอนต์โดยตรง การส่ง ping สำเร็จไม่ได้พิสูจน์เรื่องการแย่งจองสินค้าพร้อมกันหรือการส่งงานเบื้องหลัง

## ความล้มเหลวและการกู้คืน

รันการทดสอบบนเบราว์เซอร์กับร้านค้าเดโมที่แยกต่างหาก [CI workflow](../../../.github/workflows/ci.yml) จะรันการตรวจสอบทั้งหมดนี้ทุกครั้งที่มีการ push ไปยัง `develop` หรือ `main` และในทุก pull request รวมถึงบิลด์และสตาร์ต [อิมเมจ Production](../infrastructure/production.md) ด้วย

workflow ที่สองคือ [Package security](../../../.github/workflows/security.yml) จะเทียบแพ็กเกจที่ติดตั้งกับรายการปัญหาความปลอดภัยที่รู้จัก ทุกวันจันทร์และเมื่อ lock file เปลี่ยน แพ็กเกจที่ส่งถึงผู้ซื้อต้องไม่มีปัญหาเลย ส่วน [Dependabot](../../../.github/dependabot.yml) จะเปิด pull request เพื่ออัปเดตแพ็กเกจเหล่านั้น

## อ้างอิง

คำสั่งด้านล่างคือการตรวจสอบบนเครื่องพัฒนา การสร้าง schema จะเขียนลงไฟล์ที่ติดตามใน git จึงจำเป็นเฉพาะเมื่ออัปเดตสัญญา API ผลลัพธ์ของแต่ละงานถูกบันทึกไว้ใน [TASK_LOG.md](../../TASK_LOG.md)

## ฝั่งแบ็กเอนด์ (Backend)

```powershell
Set-Location C:\projects\django-vue-marketplace\backend
uv run ruff check .                                              # lint + import order
uv run mypy .                                                    # strict typing (disallow_untyped_defs)
uv run python manage.py spectacular --validate --file openapi.yaml  # OpenAPI schema is valid
uv run pytest                                                    # all suites
```

| เครื่องมือ | การตั้งค่า (`pyproject.toml`) |
| :--- | :--- |
| ruff | `target-version = "py314"`, `line-length = 100`, กฎ `E F I B UP SIM`, ยกเว้น migrations |
| mypy | `disallow_untyped_defs`, `check_untyped_defs`, `warn_return_any`, ยกเว้น migrations |
| pytest | `DJANGO_SETTINGS_MODULE = config.settings.test`, `testpaths = ["tests"]` |

### ชุดทดสอบ (`backend/tests/`)

| โฟลเดอร์ | ครอบคลุม |
| :--- | :--- |
| `architecture/` | กฎขอบเขต Clean Architecture ระดับ AST (4 การทดสอบ) |
| `accounts/` | Domain/use cases ด้วย in-memory fakes และการทดสอบรวม API ยืนยันตัวตน |
| `phase2/` | โดเมนและ API ของผู้ขาย แคตตาล็อก สต็อก และการยืนยันจำนวนคิวรี |
| `phase3/` | การแยกคำสั่งซื้อเมื่อชำระเงิน การจองสต็อก การชำระเงิน และการคืนเงิน |
| `phase4/` | การหมดอายุของการจอง แคช การวิเคราะห์ข้อมูล และตัวจำลองข้อมูล 1,000 สินค้า |
| `wave1/` | การอัปโหลดสื่อ ตัวกรอง (facets) และหน้าร้านสาธารณะ |
| `wave2/` | รีวิว คูปอง ที่อยู่ และการยกเลิกบางส่วน |
| `wave3/` | Cursor pagination, outbox notifications และ OpenAPI |
| `wave4/` | Trigram autocomplete และการแจ้งเตือนสินค้าในรายการโปรดกลับมามีสต็อก |
| `wave5/` | การนำเข้า/ส่งออก CSV, บัญชีเงินรอโอน (payout ledger), ข้อพิพาท RMA และโควตาแฟลชเซล |
| `wave6/` | หน้าคำสั่งซื้อ การคืนเงินหลังยกเลิกบางส่วน การคืนสิทธิ์โปรโมชัน การเสริมความแข็งแกร่งการเข้าสู่ระบบ การกู้คืนบัญชี งานเบื้องหลัง การเชื่อมต่อ Stripe กับตัวจำลองในเครื่อง ล็อกและเมตริก และคำขอพร้อมกันจำนวนมาก |
| `wave7/` | อีเมลแจ้งเตือนคำสั่งซื้อ การอัปเดตเวอร์ชัน `FreshCache` การทำความสะอาดเป็นชุดรายคืน timeout ของ PostgreSQL และการตอบกลับ 503 เมื่อระบบไม่ว่าง และการตรวจยอดคงเหลือซ้ำตอนอนุมัติโอนเงิน |

ใช้ PostgreSQL 18 ที่แยกต่างหากซึ่งมีสิทธิ์สร้างฐานข้อมูล และ Redis 8 ที่แยกต่างหาก สำหรับ Playwright ให้รัน migrate และ seed สแต็กพัฒนาที่แยกต่างหากก่อน เปิดใช้ปุ่มลัดผู้ซื้อเดโม และสตาร์ต Django กับ Vite บนพอร์ตตามเอกสาร การทดสอบเบราว์เซอร์จะสร้างคำสั่งซื้อและชำระเงินจริง

## ฝั่งฟรอนต์เอนด์ (Frontend)

```powershell
Set-Location C:\projects\django-vue-marketplace\frontend
npm run check:architecture    # Clean Architecture import rules
npm run generate:api-types    # regenerate types from backend/openapi.yaml
npm run type-check            # vue-tsc --build --force
npm run test:unit             # Vitest (jsdom)
npm run build                 # vue-tsc + vite build
npm run test:e2e              # Playwright (first time: npx playwright install chromium)
```

### ไฟล์ทดสอบระดับยูนิต (Unit tests)

| ไฟล์ | ครอบคลุม |
| :--- | :--- |
| `core/api/openapi-contract.spec.ts` | การตรวจสอบชนิดข้อมูล DTO ที่คัดเลือกไว้พร้อม [ความครอบคลุมขณะรันแบบจำกัด](../api/contracts.md) |
| `core/router/guards.spec.ts` | การเปลี่ยนเส้นทางตามสิทธิ์/บทบาท และปุ่มย้อนกลับหลังสลับบทบาท |
| `core/layouts/StorefrontLayout.spec.ts` | แบดจ์ตะกร้าสินค้าและส่วนหัวตามบทบาทผู้ใช้ |
| `core/design-system/BaseSelect.spec.ts` | พฤติกรรมของคอมโพเนนต์ select ที่สร้างเอง |
| `core/theme/useTheme.spec.ts` | การสลับธีมสว่าง/มืด |
| `core/i18n/i18n.spec.ts` | การสลับภาษาไทย/อังกฤษ ข้อความจากเซิร์ฟเวอร์ และค่าตัวแปรที่คงอยู่ครบทุกคำแปล |
| `features/auth/...` | ตัวแปลงข้อมูล (mapper) และ store ของระบบยืนยันตัวตน |
| `features/cart/...` | Store ของตะกร้าสินค้า |
| `features/catalog/...` | ตัวแปลงข้อมูล การจัดการ race condition ของ live search และ `useCountdown` |
| `features/orders/...` | ตัวแปลงข้อมูลของคำสั่งซื้อ |
| `features/seller/...` | ความคืบหน้าการนำเข้า CSV และสิ่งที่ร้านที่ถูกระงับมองเห็น |

### การทดสอบบนเบราว์เซอร์ (`frontend/e2e/`)

| ไฟล์ | เส้นทางผู้ใช้ (Journey) |
| :--- | :--- |
| `marketplace.spec.ts` | เลือกดูสินค้า ใส่ตะกร้า ชำระเงิน จ่ายเงิน และรับการแจ้งเตือน |
| `account-recovery.spec.ts` | สมัครสมาชิก ยืนยันอีเมล รีเซ็ตรหัสผ่าน (ต้องกำหนด `EMAIL_FILE_PATH` และโฟลเดอร์เดียวกันใน `E2E_MAIL_DIR`) |
| `seller-csv-import.spec.ts` | นำเข้าไฟล์ CSV ในพื้นหลัง |
| `language.spec.ts` | ใช้งานร้านค้าเป็นภาษาไทย |
| `edit-product.spec.ts` | แก้ไขสินค้า และปฏิเสธการแก้ไขจากหน้าเก่า |
| `delivery.spec.ts` | จ่ายค่าจัดส่ง ยืนยันว่าได้รับพัสดุ และปล่อยเงินให้ผู้ขาย |
| `card-payment.spec.ts` | ชำระเงินบนหน้าผู้ให้บริการและขอคืนเงิน (รันเฉพาะเมื่อตั้งค่า `E2E_PAYMENT_PROVIDER=stripe` พร้อมตัวจำลองเหมือนในไฟล์ CI) |

## ลำดับที่แนะนำ

1. `ruff` → `mypy` → `pytest` (รับผลตอบกลับเร็วที่สุดก่อน แล้วค่อยรันชุดทดสอบที่ช้ากว่า)
2. `spectacular` → `generate:api-types` ทุกครั้งที่มีการเปลี่ยนแปลง API
3. `check:architecture` → `type-check` → `test:unit` → `build`
4. ตรวจสอบด้วยตนเองหรือรัน Playwright บนเบราว์เซอร์

## นิยามของงานที่เสร็จสมบูรณ์ (Definition of done)

- เกณฑ์คุณภาพทั้งหมดด้านบนผ่านเป็นสีเขียว
- พฤติกรรมใหม่มีชุดทดสอบรองรับ (ทดสอบ use case ด้วย fakes หรือทดสอบรวม API)
- อัปเดตเอกสารในโฟลเดอร์นี้หากโครงสร้าง endpoint หรือโครงสร้างพื้นฐานเปลี่ยนไป
- เพิ่มรายการสรุปต่อท้ายใน [TASK_LOG.md](../../TASK_LOG.md)

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase4` ควรผ่านทั้งหมด จากนั้นเปรียบเทียบการตรวจสอบด้านแคช การหมดอายุ การวิเคราะห์ข้อมูล และสเกลกับสาขาที่เกี่ยวข้องด้านบน

ที่เกี่ยวข้อง · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)

---

ก่อนหน้า · [การแคชหมวดหมู่และตัวกรองสินค้า](../infrastructure/cache.md) · ถัดไป · [การทดสอบโหลดพร้อมกันและความเร็ว](load-testing.md)
