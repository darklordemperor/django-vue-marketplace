# ความคลาดเคลื่อนของสคีมาและ TypeScript

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · API · [English](../../api/contracts.md)

## การทดสอบสัญญาที่ผ่านเป็นสีเขียวสามารถพลาดฟิลด์ที่เปลี่ยนชื่อได้หรือไม่?

ผู้ดูแลระบบเปลี่ยนชื่อฟิลด์ในคำตอบกลับ มีไฟล์ประกอบสามส่วนที่ต้องเปรียบเทียบกัน ได้แก่ สคีมาสดจาก Django ไฟล์ YAML snapshot และไฟล์ประกาศไทป์ TypeScript ที่สร้างขึ้น

```mermaid
flowchart TD
    A["สคีมา DRF"] --> B["ไฟล์ YAML ที่ติดตามไว้"] --> C["ไทป์ที่สร้างขึ้น"] --> D["DTO ที่เขียนด้วยมือ"]
```

[backend/tests/wave3/test_wave3_cursor_notifications_openapi.py · L128–133](../../../backend/tests/wave3/test_wave3_cursor_notifications_openapi.py#L128-L133)

```python
"""Task 10: Ensure backend/openapi.yaml stays strictly in sync with drf-spectacular."""
schema_path = Path(__file__).resolve().parent.parent.parent / "openapi.yaml"
assert schema_path.is_file(), "Run `manage.py spectacular --file openapi.yaml` first."
buf = StringIO()
call_command("spectacular", stdout=buf)
assert schema_path.read_text(encoding="utf-8").strip() == buf.getvalue().strip()
```

ฝั่งแบ็กเอนด์จะเปรียบเทียบข้อความสคีมา หากไม่ตรงกันต้องตรวจสอบการเปลี่ยนแปลงของ endpoint จริงก่อนอัปเดต snapshot

[frontend/src/core/api/openapi-contract.spec.ts · L17–25](../../../frontend/src/core/api/openapi-contract.spec.ts#L17-L25)

```ts
type AssertAssignable<TSub, TSuper> = TSub extends TSuper ? true : false

describe('OpenAPI -> TypeScript Contract Alignment (Task 10)', () => {
  it('guarantees frontend DTOs remain strictly compatible with backend/openapi.yaml schemas', () => {
    const checks = {
      productSummary: true as AssertAssignable<
        components['schemas']['ProductSummaryResponse'],
        ProductSummaryResponseDto
      >,
```

ฝั่งฟรอนต์เอนด์ประกาศ conditional assignability type แต่ใช้การ cast ค่า `true` ตรงๆ การตรวจสอบตอนรันไทม์จึงเห็นเพียงค่าบูลีนเหล่านั้น ไม่ได้พาร์สคำตอบจริงหรือยืนยันแยกอิสระว่า DTO ทุกตัวตรงกันทั้งหมด

## ความล้มเหลวและการกู้คืน

สำหรับการเปรียบเทียบแบบอ่านอย่างเดียว ให้สร้างไฟล์ทั้งสองชุดในโฟลเดอร์ชั่วคราว แล้วเปรียบเทียบ [YAML](../../../backend/openapi.yaml) และ [TypeScript](../../../frontend/src/core/api/openapi.generated.ts) กับไฟล์ที่ติดตามไว้ในรีโป แนวทางตรวจสอบที่เข้มงวดกว่าที่เสนอไว้คือการบังคับให้ไทป์ที่อนุมานได้ต้อง extends `true`

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave3` ผลลัพธ์ควรผ่านทั้งหมด และควรตรวจดูการทดสอบย่อยสำหรับการต่อเนื่องของเคอร์เซอร์ การ roll back และความตรงกันของสคีมา

ที่เกี่ยวข้อง · [อ้างอิง REST API](../api/api-reference.md)

---

ก่อนหน้า · [อ้างอิง REST API](../api/api-reference.md) · ถัดไป · [ข้อผิดพลาด HTTP และการกู้คืน](../api/errors.md)
