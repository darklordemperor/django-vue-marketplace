# การค้นหาและคำแนะนำอัตโนมัติ

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/search.md) · Marketplace

## จะเกิดอะไรขึ้นหากมะลิพิมพ์เร็วกว่าผลลัพธ์ที่ตอบกลับมา?

การค้นหากาน้ำร้อนอาจส่งคำขอออกไปหลายครั้ง การหน่วงเวลา (debouncing) จะรอจังหวะหยุดพิมพ์ 300 มิลลิวินาที และรายการหลักยังติดตามด้วยว่าคำขอใดถูกส่งออกไปเป็นลำดับล่าสุด

```mermaid
flowchart TD
    A["คำที่พิมพ์"] --> B["คำค้นหลังหน่วงเวลา"] --> C["ผลลัพธ์ที่จัดอันดับแล้ว"] --> D["รายการล่าสุด"]
```

[frontend/src/features/catalog/presentation/pages/ProductListPage.vue · L207–217](../../../frontend/src/features/catalog/presentation/pages/ProductListPage.vue#L207-L217)

```ts
    if (requestId !== latestRequestId) return
    paged.value = result
  }
} catch (err) {
  if (requestId !== latestRequestId) return
  errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to load marketplace items.')
} finally {
  if (requestId === latestRequestId) {
    isLoading.value = false
  }
}
```

ผลลัพธ์ที่ตอบกลับมาช้าจะไม่สามารถเขียนทับผลลัพธ์ของคำขอใหม่กว่าได้ การตรวจสอบนี้ยังช่วยป้องกันสถานะกำลังโหลดและสถานะข้อผิดพลาดด้วย อย่างไรก็ตามมันไม่ได้ยกเลิกงานที่กำลังทำอยู่บนเซิร์ฟเวอร์

[backend/apps/catalog/infrastructure/persistence/repositories.py · L225–235](../../../backend/apps/catalog/infrastructure/persistence/repositories.py#L225-L235)

```python
vector = SearchVector("name", weight="A") + SearchVector("description", weight="B")
query = SearchQuery(term, search_type="websearch")
annotated = qs.annotate(
    search_rank=SearchRank(vector, query),
    trgm_sim=TrigramWordSimilarity(term, "name"),
).filter(
    models.Q(name__icontains=term)
    | models.Q(description__icontains=term)
    | models.Q(search_rank__gt=0.01)
    | models.Q(trgm_sim__gte=0.35)
)
```

PostgreSQL ให้น้ำหนักชื่อสินค้าสูงกว่าคำอธิบาย และเพิ่มความคล้ายคลึงแบบ trigram ซึ่งเป็นการวัดส่วนย่อยของตัวอักษรที่ซ้ำกัน ส่วนคำแนะนำอัตโนมัติใช้คิวรีแยกต่างหากที่จำกัดสูงสุด 12 รายการ โดยฝั่ง Vue ขอมาแสดง 6 รายการ

## ความล้มเหลวและการกู้คืน

การเติมคำอัตโนมัติ (Autocomplete) และปุ่มโหลดเพิ่มเติม (Load More) ใช้เส้นทางอัปเดตแยกต่างหากโดยไม่มีการตรวจสอบลำดับคำขอแบบเดียวกัน คำตอบที่มาช้าจึงอาจมาถึงสลับลำดับกันได้ แนะนำให้ใช้ปุ่มลูกศรกับปุ่ม Enter และตรวจสอบ slug ของสินค้าที่เลือกใน URL

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/wave4` ผลลัพธ์ควรผ่านทั้งหมด ลองเปรียบเทียบคิวรีที่พิมพ์ผิดกับฟิกซ์เจอร์การแจ้งเตือนเมื่อสินค้าหมดสต็อก

ที่เกี่ยวข้อง · [การแจ้งเตือนเมื่อสินค้าในรายการโปรดกลับมาพร้อมขาย](../concept/wishlist.md)

---

ก่อนหน้า · [การอนุมัติร้านค้าและความเป็นเจ้าของ](../concept/vendor-approval.md) · ถัดไป · [ตัวกรองตัวเลือกสินค้า](../concept/filters.md)
