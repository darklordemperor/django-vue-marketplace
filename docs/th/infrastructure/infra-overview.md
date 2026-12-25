# โครงสร้างพื้นฐานบนเครื่องพัฒนา

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/infra-overview.md)

## โปรเซสไหนหยุดทำงานเมื่อหน้าร้านโหลดไม่ได้?

เบราว์เซอร์ยังคงดาวน์โหลด Vue ได้แม้ว่า Django จะออฟไลน์อยู่ Vite จะส่งต่อเส้นทาง API, health และ media ไปยังเซิร์ฟเวอร์บนเครื่องโฮสต์ ส่วน Compose รันเฉพาะตัวเก็บข้อมูลทั้งสองตัวเท่านั้น

[frontend/vite.config.ts · L20–36](../../../frontend/vite.config.ts#L20-L36)

```ts
proxy: {
  '/api': {
    target: apiTarget,
    changeOrigin: true,
    // Django's development server lets only 10 connections wait, and Windows refuses the
    // rest. More requests than this wait here instead.
    agent: new Agent({ maxSockets: 8 }),
  },
  '/media': {
    target: apiTarget,
    changeOrigin: true,
  },
  '/health': {
    target: apiTarget,
    changeOrigin: true,
  },
},
```

กฎพร็อกซีทั้งสามชี้ไปยัง loopback address ของเครื่องโฮสต์ หากพอร์ต 8000 ถูกใช้งานอยู่ให้กำหนด `DEV_API_TARGET` ทั้งฝั่งฟรอนต์เอนด์และ Django รันอยู่นอกคอนเทนเนอร์ฐานข้อมูล

[compose.yaml · L12–19](../../../compose.yaml#L12-L19)

```yaml
ports:
  - "127.0.0.1:${POSTGRES_PORT:-5434}:5432"
volumes:
  - dvm_pg18_data:/var/lib/postgresql
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER:-marketplace_user} -d $${POSTGRES_DB:-marketplace_db}"]
  interval: 5s
  timeout: 5s
```

พอร์ตบนเครื่องโฮสต์จับคู่กับพอร์ตภายในของ PostgreSQL ส่วน named volume จะยังคงเก็บข้อมูลไว้หลังจากสั่งหยุดแบบปกติ และ readiness probe จะตรวจสอบเฉพาะเซอร์วิสนั้นเท่านั้น

## ความล้มเหลวและการกู้คืน

ฐานข้อมูลที่ทำงานปกติไม่ได้ยืนยันว่าแคชหรือเวิร์กเกอร์ทำงานปกติด้วย ต้องตรวจสอบแต่ละโปรเซสและพอร์ตบนโฮสต์แยกกัน volume ไม่ใช่การสำรองข้อมูลที่ผ่านการทดสอบ และยังไม่มีการบันทึกการซ้อมกู้คืนสำหรับเครื่องพัฒนา สำหรับการใช้งานบนเซิร์ฟเวอร์โปรดดูที่ [การรันบน Production ด้วย Docker](production.md)

## รูปแบบสถาปัตยกรรม: Modular Monolith

| ตัวเลือก | ความเหมาะสมกับโปรเจกต์นี้ |
| :--- | :--- |
| Plain monolith | เริ่มต้นได้เร็ว แต่เมื่อเวลาผ่านไปโมดูลจะพันกันและมองเห็นขอบเขตได้ยาก |
| **Modular monolith** (ที่เลือกใช้) | ดีพลอยเพียงชุดเดียว ฐานข้อมูลเดียว มีขอบเขตโมดูลเข้มงวดที่บังคับใช้ผ่านชุดทดสอบ |
| Microservices | มีขอบเขตระดับเครือข่ายจริง แต่ต้องจัดการ service discovery, distributed transactions (sagas), tracing และงานปฏิบัติการอีกมาก |

เหตุผลที่เลือกใช้ Modular Monolith:

- **เน้นการเรียนรู้**: เป้าหมายคือการเข้าใจแนวคิดฝั่งแบ็กเอนด์และฟรอนต์เอนด์ ไม่ใช่การดูแลระบบแบบกระจายศูนย์
- **ธุรกรรมแบบ Atomic**: การชำระเงิน (checkout) เกี่ยวข้องกับตะกร้า แคตตาล็อก สต็อก คูปอง และคำสั่งซื้อ เมื่ออยู่ในฐานข้อมูลเดียวจึงใช้ `transaction.atomic()` เพียงชุดเดียวได้
- **เส้นทางการขยายระบบที่ชัดเจน**: โมดูลต่าง ๆ สื่อสารกันผ่าน port อยู่แล้ว จึงสามารถแยกโมดูลใดก็ได้ออกมาเป็นเซอร์วิสภายหลังได้ (ดูเพิ่มเติมใน [cross-module-communication.md](../architecture/cross-module-communication.md))

## โครงสร้างการทำงานจริง (เครื่องพัฒนา)

[เปิดแผนภาพภาพรวมระบบ](../../architecture/system-overview.svg)

```mermaid
flowchart LR
  Browser["เบราว์เซอร์"] -->|http://127.0.0.1:5173| Vite["Vite dev server<br/>Vue 3 SPA"]
  Vite -->|API, media, health| Django["Django + DRF<br/>127.0.0.1:8000"]
  Django -->|psycopg 3| PG[("PostgreSQL 18<br/>127.0.0.1:5434")]
  Django -->|แคช, โควตาแฟลชเซล| Redis[("Redis 8<br/>127.0.0.1:6380")]
  Worker["Celery worker"] --> Redis
  Beat["Celery Beat"] -->|ทุก 60 วินาที| Redis
  Worker --> PG
```

| โปรเซส | คำสั่ง | พอร์ต | จำเป็น |
| :--- | :--- | :--- | :--- |
| PostgreSQL 18 (Docker `dvm-postgres18`) | `docker compose up -d --wait` | `127.0.0.1:5434 → 5432` | ใช่ |
| Redis 8 (Docker `dvm-redis8`) | `docker compose up -d --wait` | `127.0.0.1:6380 → 6379` | ใช่ |
| Django API | `uv run python manage.py runserver 8000` | `8000` | ใช่ |
| Vite dev server | `npm run dev -- --host 127.0.0.1` | `5173` | ใช่ |
| Celery worker | `uv run celery -A config worker -l info --pool=solo` | — | ไม่บังคับ |
| Celery Beat | `uv run celery -A config beat -l info` | — | ไม่บังคับ (จำเป็นสำหรับการหมดอายุอัตโนมัติ) |

Docker เปิดพอร์ตทั้งสองเซอร์วิสไว้ที่ `127.0.0.1` เท่านั้น จึงไม่สามารถเข้าถึงได้จากเครื่องอื่น การใช้พอร์ตโฮสต์ที่ไม่ใช่ค่าเริ่มต้น (`5434`, `6380`) ช่วยหลีกเลี่ยงการชนกับ PostgreSQL หรือ Redis ตัวอื่นที่ติดตั้งไว้ในเครื่อง

## ตัวเก็บข้อมูล (Data stores)

| ตัวเก็บข้อมูล | บทบาท | รายละเอียด |
| :--- | :--- | :--- |
| PostgreSQL 18 | แหล่งข้อมูลหลัก (Source of truth) สำหรับทุกโมดูล | [postgresql.md](postgresql.md) |
| Redis 8 | แคช ตัวนับโควตาแฟลชเซล ตัวกลางและที่เก็บผลลัพธ์ของ Celery | [redis-and-celery.md](redis-and-celery.md) |
| ระบบไฟล์บนเครื่อง (`backend/media/`) | รูปภาพสินค้า (เสิร์ฟโดย Django ในโหมด `DEBUG`) | `LocalMediaStorageAdapter` ภายใต้ `MediaStoragePort` |

## ความสามารถในการสังเกตการณ์ (Observability) ปัจจุบัน

- Endpoint ตรวจสอบสถานะ `GET /health/`
- Swagger UI ที่ `/api/docs/` และ schema ดิบที่ `/api/schema/`
- ทุก response จะมี header `X-Request-ID` และ `GET /metrics` ให้บริการเมตริกในรูปแบบ Prometheus
- บน [Production](production.md) ล็อกจะถูกเขียนเป็น JSON lines พร้อม id ดังกล่าว

## Production

[การรันบน Production ด้วย Docker](production.md) ครอบคลุมเรื่องเซิร์ฟเวอร์, HTTPS, ล็อก และเมตริก ส่วนที่ยังไม่ได้สร้าง:

| หัวข้อ | แผนการ |
| :--- | :--- |
| Media | เปลี่ยน `LocalMediaStorageAdapter` เป็นอแดปเตอร์สำหรับ object storage |
| Secrets | ใช้ secret manager แทนไฟล์ `.env.prod` |
| Backups | ตั้งเวลาสำรองข้อมูลอัตโนมัติพร้อมการทดสอบกู้คืน |
| Audit log | บันทึกการกระทำของแอดมินที่ไม่สามารถแก้ไขย้อนหลังได้ (ส่วนที่เหลือของ Task 18) |

## วิธีตรวจสอบ

เมื่อสต็อกและสแต็กแยกส่วนกำลังทำงานอยู่ ให้เรียก `GET /health/` ผ่าน Vite ควรได้ HTTP 200 และฐานข้อมูลสถานะ connected โดยการเรียกนี้ตรวจสอบเพียงการอ่าน SQL เท่านั้น

ที่เกี่ยวข้อง · [การตรวจสอบสถานะและการวินิจฉัยปัญหา](../infrastructure/health.md)

---

ก่อนหน้า · [ประวัติการทำงานของแอดมิน](../concept/admin-history.md) · ถัดไป · [การตรวจสอบสถานะและการวินิจฉัยปัญหา](../infrastructure/health.md)
