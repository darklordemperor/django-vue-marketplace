# สภาพแวดล้อมบนเครื่องพัฒนา

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/local-environment.md)

## ทำไมการเปลี่ยนค่า debug flag จึงดูเหมือนไม่มีผล?

นักพัฒนาสองคนที่ใช้รีโพซิทอรีเดียวกันอาจได้ค่าการตั้งค่าต่างกัน เพราะโปรเซสจะเลือก settings module ก่อนที่โมดูลหลักจะอ่านไฟล์สภาพแวดล้อมที่โฟลเดอร์ราก

```mermaid
flowchart TD
    A["ตัวแปรสภาพแวดล้อมของโปรเซส"] --> B["ค่าตั้งต้นหลัก (Base settings)"] --> C["ค่าที่เขียนทับสำหรับเครื่องพัฒนาหรือการทดสอบ"]
```

[backend/config/settings/base.py · L10–15](../../../backend/config/settings/base.py#L10-L15)

```python
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BASE_DIR.parent

load_dotenv(REPO_ROOT / ".env")
```

ไฟล์ที่โฟลเดอร์รากจะเติมค่าที่ขาดหายไป ส่วนตัวแปรที่มีอยู่แล้วในโปรเซสจะได้รับลำดับความสำคัญสูงกว่า อย่าเก็บข้อมูลลับไว้ใน version control และอย่าใส่ไว้ในตัวแปรสำหรับบิลด์ฟรอนต์เอนด์

[backend/config/settings/local.py · L5–11](../../../backend/config/settings/local.py#L5-L11)

```python
from config.settings.base import *  # noqa: F403
from config.settings.base import DATABASES as _BASE_DATABASES
from config.settings.base import SECRET_KEY as _ENV_SECRET_KEY
from config.settings.base import env_bool

DEBUG = True
SECRET_KEY = _ENV_SECRET_KEY or "insecure-dev-fallback-key-override-via-env-file-for-django-6"
```

โมดูลสำหรับเครื่องพัฒนาจะบังคับเปิดโหมด debug หลังจากนำเข้าค่าจาก base และกำหนดคีย์สำหรับพัฒนาให้หากยังไม่ได้ตั้งค่า ส่วนชุดทดสอบจะปิดโหมด debug อย่างชัดเจน ใช้แคชในหน่วยความจำ และรันงาน Celery แบบทันที (eager)

## ความล้มเหลวและการกู้คืน

การเลือกโมดูลผิดอาจเปิดเผยข้อมูลดีบักหรือเชื่อมต่อไปยังฐานข้อมูลผิดชุด ควรตรวจสอบโปรไฟล์ที่เลือกและปลายทางฐานข้อมูลก่อนรัน migration หรือสคริปต์จำลองข้อมูลเสมอ

## เครื่องมือที่ต้องติดตั้งก่อน

| เครื่องมือ | เวอร์ชัน |
| :--- | :--- |
| Docker Desktop | พร้อม Compose v2 |
| Python | 3.14 จัดการผ่าน `uv` |
| Node.js | พร้อม `npm` (สำหรับ Vite 6 / TypeScript 5.8) |

## ตัวแปรสภาพแวดล้อม

ใช้ฐานข้อมูลใหม่และอินสแตนซ์ Redis ที่แยกต่างหาก เนื่องจากการตั้งค่าข้อมูลเดโมอาจล้างสถานะในแคช คัดลอก `.env.example` ไปเป็น `.env` ที่โฟลเดอร์รากแล้วปรับค่าตามต้องการ กำหนด `DJANGO_SETTINGS_MODULE` ในโปรเซสก่อนเริ่มต้นเพื่อเขียนทับค่าของ `manage.py` ค่าด้านล่างใช้สำหรับเครื่องพัฒนา ควรใช้ `DJANGO_SECRET_KEY` ที่ไม่ซ้ำใคร และห้ามนำการตั้งค่าแบบ local ขึ้นระบบจริงเด็ดขาด

| ตัวแปร | ค่าเริ่มต้น | ใช้งานโดย |
| :--- | :--- | :--- |
| `POSTGRES_DB` | `marketplace_db` | Compose, Django |
| `POSTGRES_USER` | `marketplace_user` | Compose, Django |
| POSTGRES_PASSWORD | กำหนดรหัสผ่านส่วนตัวก่อนสร้าง volume | Compose, Django |
| `POSTGRES_HOST` | `127.0.0.1` | Django |
| `POSTGRES_PORT` | `5434` | พอร์ตโฮสต์ของ Compose, Django |
| `REDIS_URL` | `redis://127.0.0.1:6380/0` | แคชของ Django, Celery |
| `DJANGO_SETTINGS_MODULE` | `config.settings.local` | Django, Celery |
| `DJANGO_SECRET_KEY` | กำหนดค่าส่วนตัวที่ไม่ซ้ำใคร | Django |
| `DJANGO_DEBUG` | ค่าพื้นฐานเป็น false แต่ local บังคับเป็น true | Django |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Django |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | `django-cors-headers` |
| `VITE_API_BASE_URL` | `/api/v1` | HTTP client ฝั่งฟรอนต์เอนด์ |
| `CELERY_TASK_ALWAYS_EAGER` | `true` บนเครื่องพัฒนา: รันงานภายในโปรเซสเว็บทันที | Django, Celery |
| `EMAIL_FILE_PATH` | ว่าง: พิมพ์อีเมลออกเทอร์มินัล หรือระบุโฟลเดอร์เพื่อบันทึกเป็นไฟล์แทน | Django |
| `FRONTEND_BASE_URL` | `http://127.0.0.1:5173` | ลิงก์ภายในอีเมล |
| `PAYMENT_PROVIDER` | `mock_gateway` หรือ `stripe` พร้อม test keys ของคุณเอง | Django |
| `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | ว่าง ห้ามคอมมิตขึ้น git เด็ดขาด | Django |
| `THROTTLE_*` | ดูใน `config/settings/base.py` | การจำกัดอัตราคำขอ (Rate limits) |
| VITE_DEV_AUTO_LOGIN_EMAIL และ VITE_DEV_AUTO_LOGIN_PASSWORD | ตัวเลือกเสริมสำหรับเดโมเท่านั้น มองเห็นได้ในโค้ดฝั่งไคลเอนต์ | การเข้าสู่ระบบช่วงพัฒนา |

> [!CAUTION]
> ไฟล์ `.env` เก็บข้อมูลลับของเครื่องพัฒนาและห้ามคอมมิตขึ้น git โดยเด็ดขาด มีเพียง `.env.example` เท่านั้นที่ถูกติดตามในรีโพซิทอรี

## การตั้งค่าครั้งแรก

**สำหรับฐานข้อมูลว่างแบบใช้แล้วทิ้งและ Redis ที่แยกต่างหากเท่านั้น** ตัวสร้างข้อมูลเดโม [demo seeder](../../../backend/apps/catalog/management/commands/seed_demo_marketplace.py#L127-L139) จะเรียกคำสั่ง flush และล้างแคชเมื่อแคตตาล็อกที่มีข้อมูลอยู่แล้วมีจำนวนน้อยกว่าขนาดที่ร้องขอ แม้ไม่ได้ส่งแฟล็กรีเซ็ตก็ตาม ให้ข้ามคำสั่ง seed หากมีข้อมูลเดิมที่ต้องการเก็บไว้

```powershell
# 1. Infrastructure
Set-Location C:\projects\django-vue-marketplace
docker compose up -d --wait

# 2. Backend
Set-Location C:\projects\django-vue-marketplace\backend
uv sync --frozen
uv run python manage.py migrate
uv run python manage.py seed_demo_marketplace --products 1000 --orders 120
uv run python manage.py runserver 8000

# 3. Frontend (new terminal)
Set-Location C:\projects\django-vue-marketplace\frontend
npm ci
npm run dev -- --host 127.0.0.1
```

เปิด http://127.0.0.1:5173/ เพื่อใช้งานแอป และ http://127.0.0.1:8000/api/docs/ สำหรับ Swagger UI

## บัญชีเดโม

ใช้ตัวสลับบัญชีด่วนช่วงพัฒนาบนอินสแตนซ์เดโมที่แยกต่างหากเท่านั้น ห้ามนำข้อมูลบัญชีเดโมไปใช้ซ้ำในระบบอื่น

| บทบาท | อีเมล |
| :--- | :--- |
| แอดมิน (Admin) | `admin@marketplace.local` |
| เจ้าหน้าที่ (Staff) | `staff@marketplace.local` |
| ผู้ขาย (Sellers) | `seller1@marketplace.local` … `seller10@marketplace.local` |
| ผู้สมัครรออนุมัติ (Pending applicants) | `pending1@marketplace.local`, `pending2@marketplace.local` |
| ผู้ซื้อ (Buyers) | `buyer1@marketplace.local` … `buyer4@marketplace.local` |

## คำสั่งที่ใช้ประจำวัน

| งาน | คำสั่ง |
| :--- | :--- |
| เริ่มต้นโครงสร้างพื้นฐาน | `docker compose up -d --wait` |
| หยุดโครงสร้างพื้นฐาน (เก็บข้อมูลไว้) | `docker compose down` |
| ตรวจสอบสถานะคอนเทนเนอร์ | `docker compose ps` |
| สร้าง API schema ใหม่ | `uv run python manage.py spectacular --validate --file openapi.yaml` |
| สร้างชนิดข้อมูล API ฝั่งฟรอนต์เอนด์ใหม่ | `npm run generate:api-types` |

## การแก้ไขปัญหาเบื้องต้น

| อาการ | สาเหตุที่เป็นไปได้ | วิธีแก้ไข |
| :--- | :--- | :--- |
| `connection refused` บนพอร์ต 5434/6380 | Docker Desktop ยังไม่เปิดหรือคอนเทนเนอร์หยุดทำงาน | เปิด Docker Desktop แล้วรัน `docker compose up -d --wait` |
| พอร์ตถูกใช้งานอยู่แล้ว | มี PostgreSQL/Redis ตัวอื่นใช้พอร์ตเดียวกัน | เปลี่ยน `POSTGRES_PORT` หรือพอร์ตของ Redis ใน `compose.yaml` และ `.env` |
| ฟรอนต์เอนด์แสดงข้อผิดพลาดเครือข่าย | Django ไม่ได้รันบนพอร์ต 8000 | สั่งรัน `runserver 8000` |
| วนลูป `401` หลังหยุดใช้งานไปนาน | Refresh token หมดอายุ (7 วัน) | เข้าสู่ระบบใหม่อีกครั้ง |
| Celery worker ค้างบน Windows | ใช้ prefork pool ค่าเริ่มต้น | เพิ่มพารามิเตอร์ `--pool=solo` |
| ชนิดข้อมูลฟรอนต์เอนด์ไม่ตรงหลังแก้ API | ยังไม่ได้สร้าง `openapi.yaml` ใหม่ | รัน `spectacular` แล้วตามด้วย `npm run generate:api-types` |

## วิธีตรวจสอบ

จากโฟลเดอร์รากให้รัน `docker compose config -q` จากนั้นเข้าไปที่ `backend/` แล้วรัน `uv run python manage.py check` ควรไม่พบข้อผิดพลาดด้านการตั้งค่า ทั้งนี้คำสั่งทั้งสองไม่ได้ยืนยันการเชื่อมต่อเครือข่ายจริง

ที่เกี่ยวข้อง · [โครงสร้างฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [การตรวจสอบสถานะและการวินิจฉัยปัญหา](../infrastructure/health.md) · ถัดไป · [การรันบน Production ด้วย Docker](../infrastructure/production.md)
