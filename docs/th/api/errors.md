# ข้อผิดพลาด HTTP และการกู้คืน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · API · [English](../../api/errors.md)

## ข้อผิดพลาดเครือข่ายหมายความว่าคำสั่งซื้อล้มเหลวหรือไม่?

มะลิขาดการเชื่อมต่อหลังจากกดปุ่ม Place Order เบราว์เซอร์สามารถแยกแยะระหว่างการปฏิเสธจากเซิร์ฟเวอร์กับการไม่ได้รับคำตอบกลับได้ แต่ไม่สามารถสรุปได้เองว่าการเขียนข้อมูลได้ commit ลงฐานข้อมูลไปแล้วหรือไม่

```mermaid
flowchart TD
    A["ส่งฟอร์ม"] --> B["คำตอบ HTTP หรือ fetch ล้มเหลว"] --> C["แสดงข้อผิดพลาดและตรวจสอบสถานะจริง"]
```

[backend/shared_kernel/presentation/exception_handler.py · L24–31](../../../backend/shared_kernel/presentation/exception_handler.py#L24-L31)

```python
DOMAIN_STATUS_MAP: list[tuple[type[DomainError], int]] = [
    (ValidationDomainError, status.HTTP_400_BAD_REQUEST),
    (AuthenticationDomainError, status.HTTP_401_UNAUTHORIZED),
    (PermissionDeniedDomainError, status.HTTP_403_FORBIDDEN),
    (NotFoundDomainError, status.HTTP_404_NOT_FOUND),
    (ConflictDomainError, status.HTTP_409_CONFLICT),
    (ExternalServiceDomainError, status.HTTP_502_BAD_GATEWAY),
]
```

เซิร์ฟเวอร์จะจับคู่ข้อผิดพลาดทางธุรกิจที่รู้จักเข้ากับรหัสสถานะ HTTP โดยข้อมูลไม่ถูกต้อง การขาดการยืนยันตัวตน การถูกปฏิเสธสิทธิ์ การไม่พบข้อมูล และข้อขัดแย้งของสถานะต่างต้องการการรับมือที่ต่างกัน ส่วน 502 หมายความว่าผู้ให้บริการชำระเงินไม่ได้ดำเนินการตามคำขอจนเสร็จสมบูรณ์

[frontend/src/core/http/http-client.ts · L109–115](../../../frontend/src/core/http/http-client.ts#L109-L115)

```ts
} catch {
  throw new AppError({
    code: 'network_error',
    message: 'Unable to reach the marketplace API server.',
    status: 0,
  })
}
```

การเรียก `fetch` ที่ล้มเหลวจะกลายเป็นข้อผิดพลาดฝั่งไคลเอนต์ที่มีสถานะเป็นศูนย์ ส่วน 401 บนเส้นทางที่มีการป้องกันจะมีเส้นทางต่ออายุโทเคนแยกต่างหาก ตัวครอบ HTTP นี้ไม่มีการกำหนด timeout ของคำขอแบบตายตัวหรือกลไก backoff ทั่วไป

## ความล้มเหลวและการกู้คืน

ให้แก้ไขข้อผิดพลาดรายฟิลด์เมื่อได้ 400 ตรวจสอบบทบาทเมื่อได้ 403 และโหลดสถานะใหม่เมื่อได้ 409 ส่วน 429 หมายถึงส่งคำขอถี่เกินไป ให้รอสักครู่แล้วลองใหม่ สถานะ `503` พร้อม `code: "busy_try_again"` และส่วนหัว `Retry-After: 2` หมายความว่า PostgreSQL ยกเลิกการรอ lock หรือ query ที่ช้า (ดูเพิ่มเติมที่ [ไทม์เอาต์ฐานข้อมูลและการตอบกลับเมื่อระบบยุ่ง](../infrastructure/database-timeouts.md)) หากไม่ได้รับคำตอบกลับ ให้ตรวจสอบประวัติคำสั่งซื้อก่อนลองส่งซ้ำ ข้อผิดพลาดทั่วไปของเซิร์ฟเวอร์อาจไม่มีโครงสร้าง error envelope มาตรฐาน

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/accounts` ผลลัพธ์ควรผ่านทั้งหมด และสามารถเปรียบเทียบกรณีการปฏิเสธการเข้าสู่ระบบกับกรณี API ที่ยืนยันตัวตนแล้ว

ที่เกี่ยวข้อง · [ข้อมูลรับรองบัญชี](../concept/credentials.md)

---

ก่อนหน้า · [ความคลาดเคลื่อนของสคีมาและ TypeScript](../api/contracts.md) · ถัดไป · [ข้อมูลรับรองบัญชี](../concept/credentials.md)
