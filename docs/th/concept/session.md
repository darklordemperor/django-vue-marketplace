# การเข้าสู่ระบบและการต่ออายุโทเค็น

[README](../../../README.th.md#คู่มือการเรียนรู้) · [คู่มือเดินเรื่อง](../concepts.md) · [English](../../concept/session.md) · Marketplace

## ทำไมหลายคำขอจึงกลับมาทำงานต่อได้หลังจากเข้าสู่ระบบเพียงครั้งเดียว?

มะลิเปิดดูคำสั่งซื้อของเธอหลังมื้อเที่ยง access token ใช้ระบุตัวตนคำขอของเธอได้นาน 30 นาที ส่วน refresh token สามารถใช้ขอรับโทเค็นคู่ใหม่ได้นานสูงสุด 7 วันนับจากเวลาที่ออก

```mermaid
flowchart TD
    A["ได้ 401 จากคำขอที่ต้องยืนยันตัวตน"] --> B["ต่ออายุโทเค็นร่วมกัน"] --> C["ลองส่งซ้ำหนึ่งครั้ง"]
```

[frontend/src/core/http/http-client.ts · L137–148](../../../frontend/src/core/http/http-client.ts#L137-L148)

```ts
private async tryRefreshOnce(): Promise<boolean> {
  const refreshToken = this.tokenStorage.getRefreshToken()
  if (!refreshToken) {
    return false
  }
  if (!this.refreshPromise) {
    this.refreshPromise = this.performRefresh(refreshToken).finally(() => {
      this.refreshPromise = null
    })
  }
  return this.refreshPromise
}
```

HTTP client จะใช้ promise ที่กำลังทำงานอยู่ร่วมกันภายในอินสแตนซ์นั้น และล้างค่าเมื่อทำงานเสร็จ ส่วนแท็บอื่นจะมีอินสแตนซ์ของตนเองแยกกัน

[backend/apps/accounts/infrastructure/security/jwt_token_service.py · L52–62](../../../backend/apps/accounts/infrastructure/security/jwt_token_service.py#L52-L62)

```python
    user = self._user_repo.get_by_id(UUID(str(raw_user_id)))
    if user is None:
        raise AuthenticationDomainError("Account no longer exists.")
    user.ensure_active()
    claimed = str(incoming.get(jwt_settings.REVOKE_TOKEN_CLAIM, ""))
    if not constant_time_compare(claimed, self._password_fingerprint(user.id)):
        raise AuthenticationDomainError("Please sign in again.")
    incoming.blacklist()
    return self.issue_pair(user)
except TokenError as exc:
    raise AuthenticationDomainError("Refresh token is invalid or expired.") from exc
```

บริการโทเค็นจะตรวจสอบผู้ใช้ ปฏิเสธโทเค็นที่ออกก่อนการเปลี่ยนรหัสผ่านครั้งล่าสุด และนำ refresh token ที่ส่งเข้ามาขึ้นบัญชีดำ (blacklist) การออกจากระบบก็จะเพิกถอน refresh token เช่นกัน ชุดทดสอบ accounts จะตรวจสอบการนำโทเค็นกลับมาใช้ซ้ำหลังการหมุนเวียน (rotation) และหลังออกจากระบบ

## ความล้มเหลวและการกู้คืน

เบราว์เซอร์เก็บโทเค็นทั้งสองไว้ใน `localStorage` ซึ่งสคริปต์ใน origin เดียวกันสามารถอ่านได้ สองแท็บอาจเกิด race condition กันได้ หากการต่ออายุล้มเหลว ระบบจะล้างข้อมูลใน storage ให้เข้าสู่ระบบใหม่อีกครั้งและหลีกเลี่ยงการแชร์ข้อมูลที่ dump ออกมาจาก storage ส่วนข้อผิดพลาดด้านเครือข่ายเพียงอย่างเดียวจะไม่มีการลองส่งซ้ำอัตโนมัติ

## วิธีตรวจสอบ

จากโฟลเดอร์ `backend/` โดยใช้ [สภาพแวดล้อมทดสอบแบบแยกส่วน](../infrastructure/local-environment.md) ให้รัน `uv run pytest tests/accounts` ผลลัพธ์ควรผ่านทั้งหมด ลองเปรียบเทียบกรณีที่ปฏิเสธการเข้าสู่ระบบกับกรณีการเรียก API ที่ยืนยันตัวตนแล้ว

ที่เกี่ยวข้อง · [ข้อผิดพลาด HTTP และการกู้คืน](../api/errors.md)

---

ก่อนหน้า · [ข้อมูลประจำตัวบัญชีผู้ใช้](../concept/credentials.md) · ถัดไป · [การอนุมัติร้านค้าและความเป็นเจ้าของ](../concept/vendor-approval.md)
