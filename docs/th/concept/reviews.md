# รีวิวจากการซื้อที่ยืนยันแล้ว

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/reviews.md) · มาร์เก็ตเพลส

## ทำไมผู้ซื้อถึงรีวิวสินค้าที่ส่งออกไปแล้วไม่ได้?

มะลิได้รับเลขพัสดุตั้งแต่เมื่อวาน รีวิวที่ยืนยันการซื้อจะต้องมีรายการจัดส่งที่ถึงมือผู้รับแล้ว (delivered) ซึ่งมี SKU ของสินค้านั้นอยู่ แค่ส่งของออกจากร้านยังไม่เพียงพอ

```mermaid
flowchart TD
    A["แบบฟอร์มรีวิว"] --> B["ตรวจสอบข้อความและคะแนน"] --> C["ยืนยันการจัดส่งถึงมือ"] --> D["ตรวจสอบรีวิวซ้ำ"]
```

[backend/apps/reviews/application/use_cases/reviews.py · L37–44](../../../backend/apps/reviews/application/use_cases/reviews.py#L37-L44)

```python
if cmd.rating < 1 or cmd.rating > 5:
    raise ValidationDomainError("Rating must be an integer between 1 and 5.")
cleaned_title = cmd.title.strip()
cleaned_comment = cmd.comment.strip()
if len(cleaned_title) < 2 or len(cleaned_title) > 140:
    raise ValidationDomainError("Review title must be 2-140 characters.")
if len(cleaned_comment) < 5 or len(cleaned_comment) > 2000:
    raise ValidationDomainError("Review comment must be 5-2000 characters.")
```

use case จะรับคะแนนตั้งแต่ 1 ถึง 5 และตรวจสอบความยาวของหัวข้อและเนื้อหารีวิวหลังตัดช่องว่างแล้ว ก่อนที่จะไปค้นหาประวัติการซื้อ

[backend/apps/reviews/application/use_cases/reviews.py · L46–58](../../../backend/apps/reviews/application/use_cases/reviews.py#L46-L58)

```python
sub_order_id = self._purchase_port.find_delivered_sub_order_for_product(
    buyer_user_id=cmd.buyer_user_id,
    product_id=cmd.product_id,
)
if sub_order_id is None:
    raise ReviewNotEligibleError()

with self._uow:
    if self._review_repo.exists_for_buyer_and_product(
        buyer_user_id=cmd.buyer_user_id,
        product_id=cmd.product_id,
    ):
        raise DuplicateReviewError()
```

สิทธิ์ในการรีวิวขึ้นอยู่กับผู้ซื้อและตัวสินค้า การตรวจสอบรีวิวซ้ำก็อิงจากตัวสินค้าเช่นกัน ดังนั้นการซื้อตัวเลือก (variant) อื่นของสินค้าเดิมจึงไม่ได้ให้สิทธิ์รีวิวเพิ่มเป็นครั้งที่สอง

## ความล้มเหลวและการกู้คืน

ควรตรวจสอบสถานะการจัดส่งถึงมือและบัญชีผู้ซื้อที่ลงชื่อเข้าใช้ก่อน การส่งรีวิวซ้ำสำหรับสินค้าที่รีวิวไปแล้วจะทำให้เกิดความขัดแย้ง (conflict) ส่วนสรุปรีวิวสาธารณะสามารถอ่านได้โดยไม่จำเป็นต้องซื้อสินค้า

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave2` โดยคาดหวังให้ชุดทดสอบผ่านทั้งหมด ลองไล่ตามตัวอย่างแบบสองร้านค้าผ่านที่อยู่ คูปอง การยกเลิกบางส่วน และสิทธิ์การรีวิว

ที่เกี่ยวข้อง · [ที่อยู่ที่บันทึกไว้](../concept/addresses.md)

---

ก่อนหน้า · [การยกเลิกและการคืนเงิน](../concept/refunds.md) · ถัดไป · [การคืนสินค้าและข้อพิพาท](../concept/disputes.md)
