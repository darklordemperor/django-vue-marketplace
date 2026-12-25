# ประวัติการทำงานของแอดมิน

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/admin-history.md) · มาร์เก็ตเพลส

## ใครเป็นคนอนุมัติการถอนเงินครั้งนี้?

แอดมินอนุมัติร้านค้า การถอนเงิน และการคืนเงิน รวมถึงสร้างคูปองและแฟลชเซล ทุกการกระทำเหล่านี้จะเพิ่มหนึ่งบรรทัดในประวัติ: ใคร เมื่อไร ทำอะไร จำนวนเงิน และหมายเหตุ แอดมินดูได้ที่ด้านล่างของหน้าแอดมิน

```mermaid
flowchart TD
    A["แอดมินอนุมัติการถอนเงิน"] --> B["ธุรกรรมเดียวกัน"]
    B --> C["การถอนเงินได้รับอนุมัติ"]
    B --> D["เพิ่มบรรทัดในประวัติ"]
```

[backend/apps/audit/application/use_cases.py · L30–33](../../../backend/apps/audit/application/use_cases.py#L30-L33)

```python
with self._uow:
    result = run()
    self._repo.add(actor, action, describe(result))
return result
```

ทั้งสองอย่างถูกบันทึกพร้อมกัน หรือไม่บันทึกเลย จึงไม่มีการกระทำที่ไม่มีบรรทัดในประวัติ และไม่มีบรรทัดของการกระทำที่ล้มเหลว อีเมลของแอดมินถูกคัดลอกไว้ในบรรทัดนั้น จึงยังอ่านได้แม้บัญชีจะเปลี่ยนไปภายหลัง

## มีใครแก้ไขประวัติได้ไหม?

แก้ผ่านแอปไม่ได้ ตัว PostgreSQL เองเป็นผู้ปฏิเสธด้วย *trigger* ซึ่งเป็นฟังก์ชันที่ทำงานก่อนการแก้ไขหรือลบทุกครั้ง:

[backend/apps/audit/migrations/0002_append_only.py · L11–18](../../../backend/apps/audit/migrations/0002_append_only.py#L11-L18)

```sql
CREATE FUNCTION audit_entries_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'audit_entries can only be added to, not changed or deleted';
END
$$;
CREATE TRIGGER audit_entries_append_only
    BEFORE UPDATE OR DELETE ON audit_entries
    FOR EACH ROW EXECUTE FUNCTION audit_entries_append_only();
```

วิธีนี้ป้องกันความผิดพลาดและคนที่เจาะเข้ามาในแอป แต่ไม่ได้ป้องกันผู้ที่ควบคุมฐานข้อมูลได้เต็มที่ เพราะคนนั้นลบ trigger ได้

## ความล้มเหลวและการกู้คืน

การกระทำใน Django admin (`/admin/`) ไม่อยู่ในประวัตินี้ Django มีบันทึกของตนเอง หากบันทึกบรรทัดประวัติไม่ได้ การกระทำนั้นจะถูกยกเลิกด้วย และแอดมินลองใหม่ได้

เมื่อเพิ่ม endpoint ของแอดมินที่เปลี่ยนแปลงข้อมูล ให้ครอบด้วย `run_audited` หากลืม จะมีการทดสอบที่ไม่ผ่าน

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [บริการทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave7/test_audit.py` ผลลัพธ์ควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [การอนุมัติร้านค้าและความเป็นเจ้าของ](vendor-approval.md) · [ค่าคอมมิชชันและการจ่ายเงินให้ผู้ขาย](payouts.md)

---

ก่อนหน้า · [การวิเคราะห์ข้อมูลมาร์เก็ตเพลส](analytics.md) · ถัดไป · [โครงสร้างพื้นฐานในเครื่อง](../infrastructure/infra-overview.md)
