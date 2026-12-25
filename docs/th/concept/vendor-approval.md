# การอนุมัติร้านค้าและความเป็นเจ้าของ

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/vendor-approval.md) · Marketplace

## ร้านค้าที่เพิ่งลงทะเบียนใหม่สามารถจัดส่งคำสั่งซื้อของร้านอื่นได้หรือไม่?

ดาวสมัครเปิดร้านค้า บทบาทบัญชีผู้ใช้เป็นตัวเปิดทางเข้าสู่พอร์ทัล แต่รหัสร้านค้าที่ได้รับการอนุมัติคือตัวกำหนดว่าดาวสามารถแก้ไขข้อมูลชุดใดได้บ้าง

```mermaid
flowchart TD
    A["ยื่นใบสมัคร"] --> B["ผู้ดูแลระบบอนุมัติ"] --> C["บทบาทผู้ขาย"] --> D["ตรวจสอบความเป็นเจ้าของร้าน"]
```

[backend/apps/vendors/application/use_cases/review_vendor_store.py · L28–36](../../../backend/apps/vendors/application/use_cases/review_vendor_store.py#L28-L36)

```python
store = self._vendor_repo.get_for_update(cmd.store_id)
if store is None:
    raise VendorStoreNotFoundError()

if cmd.action == VendorReviewAction.APPROVE:
    updated = self._vendor_repo.save_status(store.approve())
    self._account_role_port.promote_to_seller(updated.owner_user_id)
else:
    updated = self._vendor_repo.save_status(store.suspend(cmd.reason))
```

การพิจารณาคำขอจะล็อกแถวข้อมูลร้านค้าไว้ก่อน การอนุมัติจะเลื่อนขั้นเจ้าของร้านเป็นผู้ขาย ในขณะที่การระงับร้านจะแยกไปอีกเส้นทางหนึ่ง หลังเปลี่ยนบทบาทแล้วควรโหลดข้อมูลบัญชีผู้ใช้ใหม่

[backend/apps/orders/domain/entities.py · L147–150](../../../backend/apps/orders/domain/entities.py#L147-L150)

```python
def ensure_owned_by(self, store_id: UUID) -> None:
    """Enforce seller tenant isolation (cross-tenant probes surface as 404)."""
    if self.store_id != store_id:
        raise SubOrderNotFoundError()
```

การจัดส่งสินค้าจะตรวจสอบรหัสร้านค้าเสมอแม้ผู้เรียกจะเป็นผู้ขายก็ตาม การซ่อนข้อมูลของร้านอื่นไว้หลังข้อผิดพลาดว่าไม่พบข้อมูล (404) ช่วยจำกัดการเปิดเผยข้อมูลข้ามร้านค้า

## ความล้มเหลวและการกู้คืน

เมนูนำทางที่ค้างค่าเก่าอาจแสดงผลไม่ตรงกับสิทธิ์ฝั่ง API พนักงาน (`staff`) สามารถอ่านรายการผู้ดูแลระบบบางส่วนได้ แต่การอนุมัติร้านค้าต้องใช้ผู้ดูแลแพลตฟอร์ม (`admin`) ควรตรวจสอบสถานะร้านค้าก่อนส่งต่อปัญหา

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/phase2` ผลลัพธ์ควรผ่านทั้งหมด ตรวจสอบ assertion เรื่องการอนุมัติร้านและการปฏิเสธการเข้าถึงข้ามร้านค้า

ที่เกี่ยวข้อง · [โครงสร้างฝั่งฟรอนต์เอนด์](../architecture/frontend-structure.md)

---

ก่อนหน้า · [การเข้าสู่ระบบและการต่ออายุโทเค็น](../concept/session.md) · ถัดไป · [การค้นหาและคำแนะนำอัตโนมัติ](../concept/search.md)
