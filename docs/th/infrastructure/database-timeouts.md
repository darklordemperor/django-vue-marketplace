# การตั้งค่า Timeout ของฐานข้อมูลและการตอบกลับเมื่อระบบไม่ว่าง

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/database-timeouts.md)

## จะเกิดอะไรขึ้นเมื่อคิวรีที่ช้าหรือแถวที่ถูกล็อกหนึ่งจุดทำให้ผู้ซื้อคนอื่นติดค้างไปด้วย?

หากไม่มีการจำกัดเวลาของฐานข้อมูล ธุรกรรมที่ค้างอยู่เพียงรายการเดียวหรือคิวรีที่หนักมากอาจทำให้เวิร์กเกอร์ของ Gunicorn ค้างสะสมจนทั้งมาร์เก็ตเพลซหยุดตอบสนอง ตัวเลือกเซสชันของ PostgreSQL จึงถูกใช้เพื่อจำกัดเวลาที่คำขอเว็บแต่ละรายการจะรอการล็อก รันคิวรี หรือเปิดธุรกรรมทิ้งไว้โดยไม่ทำอะไร

```mermaid
flowchart TD
    A["คำขอ API เข้าสู่ PostgreSQL"] --> B{"ทำงานเสร็จภายในเวลาที่กำหนดหรือไม่?"}
    B -->|ใช่| C["ตอบกลับ HTTP ตามปกติ"]
    B -->|Lock timeout 5 วินาที / Statement 30 วินาที / Deadlock| D["OperationalError (BUSY_ERRORS)"]
    D --> E["HTTP 503 busy_try_again + Retry-After: 2"]
```

[backend/config/settings/base.py · L103–113](../../../backend/config/settings/base.py#L103-L113)

```python
# One stuck request must not make everyone else wait forever. 0 switches a limit off.
"OPTIONS": {
    "options": " ".join(
        f"-c {name}={os.getenv(variable, default)}"
        for name, variable, default in (
            ("lock_timeout", "DB_LOCK_TIMEOUT_MS", "5000"),
            ("statement_timeout", "DB_STATEMENT_TIMEOUT_MS", "30000"),
            ("idle_in_transaction_session_timeout", "DB_IDLE_TIMEOUT_MS", "60000"),
        )
    )
},
```

ทุกการเชื่อมต่อที่ Django เปิดจะกำหนดขีดจำกัดของ PostgreSQL ไว้ 3 ค่า ได้แก่ รอการล็อกไม่เกิน 5 วินาที รันคำสั่งเดี่ยวไม่เกิน 30 วินาที และเปิดธุรกรรมค้างไว้โดยไม่มีกิจกรรมไม่เกิน 60 วินาที การตั้งค่าตัวแปรเป็น `0` จะปิดขีดจำกัดนั้น โดยเซอร์วิส `migrate` ใน [compose.prod.yaml](../../../compose.prod.yaml#L64-L67) ตั้งค่า `DB_STATEMENT_TIMEOUT_MS: "0"` เพื่อไม่ให้การปรับสคีมาขนาดใหญ่ถูกตัดกลางคัน

[backend/shared_kernel/presentation/exception_handler.py · L34–35](../../../backend/shared_kernel/presentation/exception_handler.py#L34-L35)

```python
# Someone else held a row too long, or a query passed the time limit. Trying again can work.
BUSY_ERRORS = (pg_errors.LockNotAvailable, pg_errors.DeadlockDetected, pg_errors.QueryCanceled)
```

[backend/shared_kernel/presentation/exception_handler.py · L57–69](../../../backend/shared_kernel/presentation/exception_handler.py#L57-L69)

```python
if isinstance(exc, OperationalError) and isinstance(exc.__cause__, BUSY_ERRORS):
    logger.warning("Database busy: %s", type(exc.__cause__).__name__)
    return Response(
        {
            "error": {
                "code": "busy_try_again",
                "message": "The shop is very busy right now. Please try again.",
                "details": {},
            }
        },
        status=status.HTTP_503_SERVICE_UNAVAILABLE,
        headers={"Retry-After": "2"},
    )
```

เมื่อ PostgreSQL ยกเลิกคำสั่งหรือการรอล็อก ตัวจัดการข้อยกเว้นกลางของ DRF จะแปลง `LockNotAvailable`, `DeadlockDetected` และ `QueryCanceled` ให้เป็น `503 Service Unavailable` ที่มีโครงสร้างชัดเจนพร้อม `code: "busy_try_again"` และ header `Retry-After: 2` แทนที่จะคืนค่า 500 ที่ไม่มีโครงสร้าง

## ความล้มเหลวและการกู้คืน

การตอบกลับ `503 busy_try_again` จะ rollback ธุรกรรมฐานข้อมูลอย่างสมบูรณ์ จึงไม่มีการเขียนข้อมูลบางส่วนค้างไว้ ไคลเอนต์สามารถลองส่งคำขอซ้ำได้อย่างปลอดภัยเมื่อใช้ [idempotency key](../concept/retries.md) หากพบคำเตือน `Database busy` พุ่งสูงขึ้นในล็อก ควรตรวจสอบคิวรีที่รันนานและการแย่งชิงล็อกก่อนตัดสินใจเพิ่มค่า timeout

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](local-environment.md) ให้รัน `uv run pytest tests/wave7/test_database_limits.py` ควรผ่านทั้งหมด ซึ่งยืนยันว่า timeout ระดับเซสชันของ PostgreSQL ทำงานอยู่ และการยกเลิกจากการล็อกหรือคำสั่งหมดเวลาจะคืนค่า `503` พร้อม `busy_try_again` และ `Retry-After: 2`

ที่เกี่ยวข้อง · [สคีมาฐานข้อมูล PostgreSQL](postgresql.md) · [ข้อผิดพลาด HTTP และการกู้คืน](../api/errors.md)

---

ก่อนหน้า · [สคีมาฐานข้อมูล PostgreSQL](postgresql.md) · ถัดไป · [ต้นทุนคิวรีของแคตตาล็อก](query-cost.md)
