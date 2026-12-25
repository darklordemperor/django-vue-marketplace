# การตรวจสอบสถานะและการวินิจฉัยปัญหา

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/health.md)

## การสั่งซื้อล้มเหลวได้หรือไม่ในขณะที่สถานะ health ยังเป็นสีเขียว?

ผู้ดูแลระบบอาจเห็นว่าหน้าร้านยังใช้งานได้แต่คำสั่งซื้อล้มเหลว เนื่องจาก public health endpoint รันคำสั่งคิวรีฐานข้อมูลเพียงคำสั่งเดียวเท่านั้น ส่วนประกอบอื่นที่ระบบพึ่งพาต้องตรวจสอบแยกต่างหาก

```mermaid
flowchart TD
    A["GET health"] --> B["การเชื่อมต่อ SQL ของ Django"] --> C["ตอบกลับสถานะ Connected"]
```

[backend/shared_kernel/presentation/views.py · L32–36](../../../backend/shared_kernel/presentation/views.py#L32-L36)

```python
def get(self, request: Request) -> Response:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1;")
        cursor.fetchone()
    return Response({"status": "ok", "database": "connected"}, status=status.HTTP_200_OK)
```

ตัวตรวจสอบจะรันคิวรีค่าคงที่และอ่านผลลัพธ์หนึ่งแถวก่อนคืนค่าฟิลด์ status และ database โดยไม่ได้ตรวจสอบสถานะ migrations ข้อมูลในแคช หรืองานที่ค้างอยู่ในคิว

[backend/tests/accounts/test_auth_api_integration.py · L10–15](../../../backend/tests/accounts/test_auth_api_integration.py#L10-L15)

```python
@pytest.mark.django_db
def test_health_check_endpoint_reports_postgres_connected() -> None:
    client = APIClient()
    response = client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
```

การทดสอบ API จะตรวจสอบสถานะสำเร็จและเนื้อหาการตอบกลับกับฐานข้อมูลทดสอบเท่านั้น แต่ไม่ได้จำลองกรณีการเชื่อมต่อล้มเหลว

## ความล้มเหลวและการกู้คืน

จากโฟลเดอร์รากของโปรเจกต์ให้ตรวจสอบด้วย `docker compose ps` จากนั้นเปรียบเทียบ `/health/` บนพอร์ต 5173 และ 8000 หากล้มเหลวเฉพาะพอร์ตแรกให้ตรวจสอบ Vite หากสำเร็จทั้งคู่ให้ตรวจสอบ Redis ด้วย `docker compose exec redis redis-cli ping` และตรวจสอบจำนวนรายการที่เกินกำหนดแยกต่างหาก การได้คำตอบ `PONG` เพียงอย่างเดียวไม่สามารถยืนยันได้ว่าเวิร์กเกอร์กำลังทำงานอยู่ ให้ดูที่ `GET /metrics` เพื่อตรวจจำนวนงาน การแจ้งเตือน และการคืนเงินที่รอคิวอยู่

## วิธีตรวจสอบ

เมื่อสแต็กแยกส่วนกำลังทำงานอยู่ ให้เรียก `GET /health/` ผ่าน Vite ควรได้ HTTP 200 และฐานข้อมูลสถานะ connected โดยการเรียกนี้ตรวจสอบเพียงการอ่าน SQL เท่านั้น

ที่เกี่ยวข้อง · [โครงสร้างพื้นฐานบนเครื่องพัฒนา](../infrastructure/infra-overview.md)

---

ก่อนหน้า · [โครงสร้างพื้นฐานบนเครื่องพัฒนา](../infrastructure/infra-overview.md) · ถัดไป · [สภาพแวดล้อมบนเครื่องพัฒนา](../infrastructure/local-environment.md)
