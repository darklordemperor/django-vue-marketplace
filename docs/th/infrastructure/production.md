# การรันบน Production ด้วย Docker

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/production.md)

## อะไรบ้างที่รันอยู่บนเซิร์ฟเวอร์?

ไฟล์ [Dockerfile](../../../Dockerfile) เพียงไฟล์เดียวสร้างอิมเมจสองตัว และ [compose.prod.yaml](../../../compose.prod.yaml) จะสตาร์ตอิมเมจเหล่านั้นพร้อมกับ PostgreSQL และ Redis บนเครื่องเดียวกัน

```mermaid
flowchart LR
  Buyer["เบราว์เซอร์"] -->|HTTPS| Web["web: Caddy<br/>แอป Vue, ไฟล์สแตติก, รูปภาพ"]
  Web -->|/api, /admin, /health| Backend["backend: gunicorn"]
  Backend --> PG[("postgres")]
  Backend --> Redis[("redis")]
  Beat["beat: งานกวาดล้างและทำความสะอาดรายคืน"] --> Redis
  Redis --> Worker["worker: อีเมล, การคืนเงิน,<br/>นำเข้าข้อมูล, แจ้งเตือน, หมดอายุ"]
  Worker --> PG
  Backup["backup: สำรองข้อมูลรายวัน<br/>+ ทดสอบกู้คืนบนฐานข้อมูลชั่วคราว"] --> PG
```

| เซอร์วิส | หมายเหตุ |
| :--- | :--- |
| `web` | เซอร์วิสเดียวที่เปิดพอร์ตสู่ภายนอก [Caddy](../../../deploy/Caddyfile) จัดการขอและต่ออายุใบรับรอง HTTPS อัตโนมัติ |
| `migrate` | อัปเดตฐานข้อมูล (`DB_STATEMENT_TIMEOUT_MS=0`) แล้วจบการทำงาน เซอร์วิสอื่นจะรอให้ตัวนี้ทำงานเสร็จก่อน |
| `backend` | รันด้วยผู้ใช้ทั่วไปบนระบบไฟล์แบบอ่านอย่างเดียว (read-only) |
| `worker` | **จำเป็น** หากไม่มีจะไม่สามารถส่งอีเมล คืนเงิน นำเข้า CSV หรือส่งการแจ้งเตือนได้ |
| `beat` | **จำเป็น และต้องมีเพียงตัวเดียว** เริ่มต้นงานกวาดล้างทุกนาทีและงานทำความสะอาดรายคืน |
| `backup` | รัน [deploy/backup.sh](../../../deploy/backup.sh) ทุกวัน พร้อมตรวจสอบไฟล์สำรองแต่ละชุดด้วยการกู้คืนลงฐานข้อมูลชั่วคราว |

## เริ่มต้นใช้งาน

โดเมนต้องชี้มายังเซิร์ฟเวอร์และเปิดพอร์ต 80 กับ 443 ไว้เรียบร้อยแล้ว

```powershell
Copy-Item .env.prod.example .env.prod   # then fill it in
docker compose --env-file .env.prod -f compose.prod.yaml up -d --build --wait
docker compose --env-file .env.prod -f compose.prod.yaml exec backend python manage.py createsuperuser
```

รันคำสั่งที่สองซ้ำเมื่อต้องการดีพลอยเวอร์ชันใหม่ ท้ายไฟล์ `.env.prod.example` มีตัวอย่างค่าสำหรับลองรันบนเครื่องตัวเองโดยไม่ต้องมีโดเมน

Django จะปฏิเสธการเริ่มต้นหากขาดค่าที่จำเป็น ยังคงใช้ค่าตัวอย่างสาธารณะ หรือเปิดใช้การชำระเงินจำลองโดยไม่ได้ตั้งค่า `ALLOW_SIMULATED_PAYMENTS=true` ระบบรับเฉพาะ Stripe **test** keys เท่านั้น ดังนั้นชุดติดตั้งนี้จึงยังไม่สามารถรับเงินจริงได้

## ล็อก (Logs)

แต่ละบรรทัดจาก `backend`, `worker` และ `beat` คือออบเจกต์ JSON หนึ่งตัว ทุกคำขอจะได้รับรหัสที่ส่งกลับใน header `X-Request-ID` งานเบื้องหลังที่ถูกเรียกจากคำขอนั้นจะพกรหัสเดียวกันไปด้วย ทำให้ค้นหาเพียงครั้งเดียวก็เห็นเรื่องราวทั้งหมด:

```powershell
docker compose --env-file .env.prod -f compose.prod.yaml logs --no-log-prefix backend worker | Select-String "<request id>"
```

บรรทัดล็อกของคำขอจะมี method, path, status, เวลาที่ใช้ และ user id โดยตัด query string ออกเพราะอาจมีข้อมูลส่วนบุคคล โค้ดส่วนนี้อยู่ใน [observability.py](../../../backend/shared_kernel/infrastructure/observability.py) และ [middleware](../../../backend/shared_kernel/presentation/observability.py)

## เมตริก (Metrics)

`http://backend:8000/metrics` อยู่ในรูปแบบ Prometheus โดย Caddy ไม่ได้เปิดเผยเส้นทางนี้สู่ภายนอก จึงควรรันตัวเก็บเมตริกในเครือข่าย Docker เดียวกัน (โปรเจกต์ไม่ได้รวมตัวเก็บเมตริกหรือแดชบอร์ดมาให้)

| เมตริก | สิ่งที่ควรเฝ้าระวัง |
| :--- | :--- |
| `marketplace_http_requests_total` | สัดส่วนรหัส `status="5xx"` ที่เพิ่มขึ้น |
| `marketplace_http_request_duration_seconds` | เส้นทางที่ตอบสนองช้า |
| `marketplace_task_queue_length` | ตัวเลขที่เพิ่มขึ้นเรื่อย ๆ บ่งชี้ว่าเวิร์กเกอร์ล่มหรือทำงานช้าเกินไป |
| `marketplace_outbox_events{status="pending"}` | เช่นเดียวกัน สำหรับระบบแจ้งเตือน |
| `marketplace_notification_emails{status="failed"}` | อีเมลที่ไม่สามารถส่งได้หลังลองซ้ำหรือถูกปลายทางปฏิเสธ |
| `marketplace_gateway_refunds{status="failed"}` | หากมากกว่า 0 ต้องให้เจ้าหน้าที่ดำเนินการคืนเงินเอง โดยมีรายการอยู่ใน Django admin |

## ความล้มเหลวและการกู้คืน

เซอร์วิส `backup` จะบันทึกไฟล์สำรองฐานข้อมูลรายวันที่ผ่านการตรวจสอบแล้ว และคัดลอกรูปภาพที่อัปโหลดจาก volume `media` ไปเก็บใน `BACKUP_DIR` (ค่าเริ่มต้นคือ `./backups` เก็บไว้ `BACKUP_KEEP_DAYS=14` วัน) ควรสำเนาโฟลเดอร์นี้ไปยังเครื่องอื่นด้วย เพื่อไม่ให้ฮาร์ดดิสก์พังแล้วเสียทั้งข้อมูลจริงและไฟล์สำรอง ดูคำสั่งสำรองและกู้คืนแบบ atomic ได้ที่ [การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน](backups.md)

คำสั่ง `down` จะเก็บข้อมูลทั้งหมดไว้ ส่วน `down -v` จะลบข้อมูลทั้งหมด

## วิธีตรวจสอบ

งาน `production` ใน [ci.yml](../../../.github/workflows/ci.yml) จะบิลด์และสตาร์ตทุกเซอร์วิสด้วยค่าจำลอง ทดสอบเรียกหน้าเว็บ API และสไตล์ของหน้าแอดมิน ตรวจสอบว่าเมตริกยังคงเป็นส่วนตัว และรันการซ้อม `backup.sh now` และ `backup.sh restore` แบบครบวงจร หากต้องการวัดปริมาณงานบนเครื่องตัวเองกับชุดทดสอบที่ `http://localhost:8088` โปรดดู [การทดสอบโหลดพร้อมกันและความเร็ว](../development/load-testing.md)

ที่เกี่ยวข้อง · [การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน](backups.md) · [Redis และ Celery](redis-and-celery.md)

---

ก่อนหน้า · [สภาพแวดล้อมบนเครื่องพัฒนา](local-environment.md) · ถัดไป · [การสำรองข้อมูลอัตโนมัติและการทดสอบกู้คืน](backups.md)
