# การแคชหมวดหมู่และตัวกรองสินค้า

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · โครงสร้างพื้นฐาน · [English](../../infrastructure/cache.md)

## ทำไมตัวอ่านที่ช้าจึงไม่สามารถเขียนทับการอัปเดตแคตตาล็อกใหม่ได้?

Facet คือตัวเลือกตัวกรองสินค้า เช่น สีของสินค้า รูปแบบ cache-aside แบบดั้งเดิมจะลบคีย์เมื่อมีการเขียนข้อมูล ซึ่งเปิดช่องให้เกิด race condition: ตัวอ่านที่ช้าซึ่งคิวรี PostgreSQL *ก่อน* การเขียน อาจนำผลลัพธ์เก่ามาเก็บลงแคช *หลัง* การลบคีย์ เพื่อป้องกันไม่ให้ข้อมูลเก่ากลับมา แคตตาล็อกและร้านค้าจึงใช้ `FreshCache` ซึ่งใส่โทเค็นเวอร์ชันแยกตามกลุ่มไว้ในคีย์แคชทุกตัว และเลื่อนเวอร์ชันก็ต่อเมื่อ PostgreSQL คอมมิตสำเร็จแล้วเท่านั้น

[![FreshCache แบบมีเวอร์ชันช่วยป้องกันไม่ให้ตัวอ่านที่ช้าเขียนทับข้อมูลที่คอมมิตใหม่กว่า](../../infrastructure/fresh-cache-versioning.jpg)](../../infrastructure/fresh-cache-versioning.jpg)

```mermaid
flowchart TD
    A["อ่านคีย์เวอร์ชันปัจจุบัน"] --> B["ค้นหา prefix:group:version"]
    B -->|พบในแคช| C["คืนค่าจากแคช"]
    B -->|ไม่พบ| D["โหลดจาก PostgreSQL"] --> E["เก็บลง prefix:group:version พร้อม TTL"]
    F["การเขียนคอมมิตใน PostgreSQL"] --> G["transaction.on_commit: ตั้ง UUID เวอร์ชันใหม่"]
```

[backend/shared_kernel/infrastructure/fresh_cache.py · L24–40](../../../backend/shared_kernel/infrastructure/fresh_cache.py#L24-L40)

```python
def get_or_load[T](self, group: str, load: Callable[[], T | None]) -> T | None:
    version = cache.get_or_set(self._version_key(group), self._new_version, timeout=None)
    key = f"{self._prefix}{group}:{version}"
    cached = cast("T | None", cache.get(key))
    if cached is not None:
        return cached
    loaded = load()
    if loaded is not None:
        cache.set(key, loaded, timeout=self._ttl_seconds)
    return loaded

def forget(self, group: str) -> None:
    """Start a new version once the current transaction is saved."""
    transaction.on_commit(
        lambda: cache.set(self._version_key(group), self._new_version(), timeout=None),
        robust=True,
    )
```

หากตัวอ่านเริ่มทำงานบนเวอร์ชัน `v1` แล้วมีการเขียนพร้อมกันที่คอมมิตและเลื่อนคีย์เวอร์ชันเป็น `v2` เมื่อตัวอ่านที่ช้าทำงานเสร็จและเขียนลง `v1` ก็จะไม่มีใครอ่าน `v1` อีกต่อไปและมันจะหมดอายุไปเองตามธรรมชาติ

[backend/apps/catalog/infrastructure/persistence/repositories.py · L52–62](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L52-L62)

```python
_categories_cache = FreshCache("catalog:active_categories:v2:", ttl_seconds=300)
_facets_cache = FreshCache("catalog:facets:v2:", ttl_seconds=180)

@staticmethod
def _product_queryset() -> models.QuerySet[ProductModel]:
    return ProductModel.objects.select_related("category").prefetch_related("skus", "images")

def _invalidate_facets_cache(self, category_slug: str = "") -> None:
    self._facets_cache.forget("")
    if category_slug:
        self._facets_cache.forget(category_slug)
```

หมวดหมู่จะถูกแคชไว้ 300 วินาที ตัวกรอง (facets) 180 วินาที และการค้นหาข้อมูลร้านค้าสาธารณะ (`DjangoVendorRepository`) 300 วินาที การสร้างสินค้าและการอัปเดตสถานะจะเลื่อนทั้งเวอร์ชันตัวกรองรวมและเวอร์ชันเฉพาะหมวดหมู่หลังจากคอมมิต

## ความล้มเหลวและการกู้คืน

เนื่องจาก `forget` ใช้ `transaction.on_commit(..., robust=True)` การเขียนที่ถูก rollback จะไม่เปลี่ยนเวอร์ชันและไม่ก่อให้เกิด cache miss โดยไม่จำเป็น ระบบยังไม่ได้ทำ request coalescing (singleflight) สำหรับกรณีเกิด miss พร้อมกันบนเวอร์ชันใหม่ และหาก Redis ใช้งานไม่ได้ ข้อผิดพลาดจะส่งต่อออกมาจาก cache backend โดยตรง

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` พร้อม [เซอร์วิสทดสอบที่แยกต่างหาก](local-environment.md) ให้รัน `uv run pytest tests/wave7/test_fresh_cache.py tests/phase4` ควรผ่านทั้งสองชุด รวมถึงการทดสอบ race condition ที่ตัวอ่านที่ช้าทำงานเสร็จหลังการเขียนคอมมิตแล้ว

ที่เกี่ยวข้อง · [Redis และ Celery](redis-and-celery.md) · [การหมดอายุของคำสั่งซื้อที่ยังไม่ชำระเงิน](../concept/expiry.md)

---

ก่อนหน้า · [การเก็บรักษาข้อมูลและการทำความสะอาดเป็นชุดรายคืน](cleanup.md) · ถัดไป · [การทดสอบและเกณฑ์คุณภาพ](../development/testing-and-quality-gates.md)
