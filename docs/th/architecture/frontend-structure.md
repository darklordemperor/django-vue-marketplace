# โครงสร้างฟรอนต์เอนด์

[README](../../../README.th.md) · [คู่มือเดินเรื่อง](../concepts.md) · สถาปัตยกรรม · [English](../../architecture/frontend-structure.md)

## เบราว์เซอร์ตัดสินใจอย่างไรว่าจะเปิดพอร์ทัลไหน?

ผู้ขายกดบุ๊กมาร์กเพื่อเข้าสู่แดชบอร์ด Vue จะเมาท์แอปพลิเคชัน และตัวเราเตอร์จะรอสถานะบัญชีก่อนเลือกหน้าจอที่จะแสดง

[frontend/src/main.ts · L12–17](../../../frontend/src/main.ts#L12-L17)

```ts
const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(createAppRouter())
app.mount('#app')
```

Pinia จัดเตรียมสถานะส่วนกลางก่อนการนำทางจะเริ่มต้น เส้นทาง (route) สามารถโหลดโค้ดของฟีเจอร์เฉพาะเมื่อมีการเข้าชมเท่านั้น

[frontend/src/core/router/guards.ts · L27–33](../../../frontend/src/core/router/guards.ts#L27-L33)

```ts
if (!authStore.isInitialized) {
  await authStore.initializeSession()
}

if (to.meta.guestOnly && authStore.isAuthenticated) {
  return { path: '/', replace: true }
}
```

การกู้คืนเซสชันจะทำงานก่อนการตัดสินใจเรื่องหน้าสำหรับผู้เยี่ยมชม (guest-only) นอกจากนี้ guard ยังตรวจสอบบทบาท (roles) ที่จำเป็นสำหรับเส้นทางที่จำกัดสิทธิ์ด้วย

## ความล้มเหลวและการกู้คืน

บุ๊กมาร์กเก่าอาจพาผู้ใช้กลับไปหน้าแรกเมื่อกดย้อนกลับในประวัติเบราว์เซอร์ การเข้าถึงเส้นทางเพียงอย่างเดียวไม่ได้ให้สิทธิ์เรียก API ควรตรวจสอบคำตอบจากเซิร์ฟเวอร์ควบคู่กับ URL เสมอ

## อ้างอิง

สแตกเทคโนโลยี: Vue 3.5 (`<script setup lang="ts">`), TypeScript 5.8, Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), Pinia 3, Vue Router 4, Vitest, Playwright, `openapi-typescript`

ไลบรารีที่จำเป็นตอนรันไทม์มีเพียง `vue`, `vue-router` และ `pinia` ส่วนการเรียก HTTP ใช้ `fetch` API มาตรฐานของเบราว์เซอร์

## โครงสร้างระดับบนสุด

```text
frontend/
├── src/
│   ├── assets/main.css          # Anodized Studio design tokens (@theme) + dark mode
│   ├── core/                    # Cross-feature infrastructure
│   │   ├── api/openapi.generated.ts  # Types generated from backend/openapi.yaml
│   │   ├── design-system/       # BaseButton, BaseCard, BaseInput, BaseSelect, BaseModal, BaseBadge, BaseSkeleton, ...
│   │   ├── di/container.ts      # Composition root (repositories + use cases)
│   │   ├── error/app-error.ts   # Normalized API error
│   │   ├── format/money.ts      # formatSatangToThb()
│   │   ├── http/                # HttpClient (JWT + single-flight refresh), TokenStorage
│   │   ├── layouts/             # StorefrontLayout, SellerDashboardLayout, AdminLayout, DevQuickSwitchBar
│   │   ├── router/              # Routes + role guards
│   │   └── theme/useTheme.ts    # Light/dark toggle
│   └── features/                # One folder per feature
│       ├── auth/ catalog/ cart/ orders/ payouts/ reviews/
│       ├── inventory/ notifications/ vendors/
│       └── seller/ admin/ storefront/   # Portal pages composing other features
├── scripts/check-architecture.mjs
├── e2e/marketplace.spec.ts      # Playwright end-to-end test
└── vite.config.ts
```

## โครงสร้างภายในหนึ่งฟีเจอร์

```text
features/catalog/
├── domain/
│   ├── entities/catalog.ts            # ProductSummary, ProductDetail, FlashSaleItem, ...
│   ├── repositories/catalog-repository.ts
│   └── use-cases/catalog.use-cases.ts
├── data/
│   ├── dto/catalog.dto.ts             # snake_case wire types
│   ├── mappers/catalog.mapper.ts      # DTO → entity
│   ├── datasources/catalog-api.datasource.ts
│   └── repositories/catalog.repository.impl.ts
└── presentation/
    ├── pages/        ProductListPage.vue, ProductDetailPage.vue, WishlistPage.vue
    ├── components/   ProductCard.vue, SkuVariantPicker.vue, FlashSaleStrip.vue
    ├── composables/  useDebounce.ts, useIntersectionObserver.ts, useCountdown.ts
    └── stores/       wishlist.store.ts
```

## การไหลของข้อมูล

[เปิดแผนภาพการไหลของข้อมูลใน Vue](../../architecture/frontend-architecture.svg)

```mermaid
flowchart TD
  Page["หน้าเว็บ / คอมโพเนนต์"] -->|dependency injection| Repo["อินเทอร์เฟซ Repository"]
  Repo -.นำไปใช้งานจริงโดย.-> Impl["RepositoryImpl"]
  Impl --> DS["ApiDataSource"]
  DS --> HTTP["HttpClient (fetch + JWT)"]
  HTTP --> API["/api/v1 (Vite proxy → Django)"]
  Impl --> Mapper["ตัวแปลง DTO → Entity"]
```

## Dependency Injection

`src/core/di/container.ts` จะสร้าง repository และ use case ทุกตัวเพียงครั้งเดียวแล้วเปิดให้เรียกใช้ผ่าน `getContainer()` ในการทดสอบจะเรียก `setContainerForTests()` เพื่อฉีดตัวจำลอง (fakes) เข้าไป ตัวอย่างเช่น `ProductListPage.spec.ts` ใช้ catalog repository แบบควบคุมได้เพื่อทดสอบ race condition ในการค้นหาแบบทันที

## ไคลเอนต์ HTTP

`src/core/http/http-client.ts`:

- แนบส่วนหัว `Authorization: Bearer <access>` เว้นแต่จะตั้งค่า `skipAuth`
- เมื่อเจอ 401 ที่เข้าเงื่อนไขภายในอินสแตนซ์ไคลเอนต์เดียวกัน จะทำการ**รีเฟรชโทเคนร่วมกันเพียงครั้งเดียว** (`POST /auth/refresh/`) แม้หลายคำขอจะล้มเหลวพร้อมกัน จากนั้นจึงส่งคำขอเดิมซ้ำ
- แปลงโครงสร้างข้อผิดพลาดจากแบ็กเอนด์ให้เป็น `AppError`

## เส้นทางและ Guards

| เส้นทาง (Path) | เลย์เอาต์ | สิทธิ์เข้าถึง |
| :--- | :--- | :--- |
| `/`, `/products/:slug`, `/stores/:slug` | Storefront | สาธารณะ |
| `/cart` | Storefront | สาธารณะ (ตะกร้าผู้เยี่ยมชม) |
| `/checkout`, `/orders`, `/orders/:id`, `/wishlist`, `/seller/apply` | Storefront | เข้าสู่ระบบแล้ว |
| `/auth/login`, `/auth/register` | Storefront | เฉพาะผู้เยี่ยมชม |
| `/seller` | Seller dashboard | `seller` |
| `/admin` | Admin | `staff`, `admin` |
| `/forbidden` | Storefront | แสดงเมื่อบทบาทไม่ตรงตามสิทธิ์ |

`src/core/router/guards.ts` จะอ่านค่า `meta.requiresAuth`, `meta.guestOnly` และ `meta.roles` ผู้ใช้ที่ยังไม่เข้าสู่ระบบจะถูกพาไปหน้าเข้าสู่ระบบพร้อมพารามิเตอร์ `?redirect=` ส่วนผู้ที่เข้าตรงโดยบทบาทไม่ตรงสิทธิ์จะถูกพาไปที่ `/forbidden`

## ระบบดีไซน์ — Anodized Studio

กำหนดไว้ใน `src/assets/main.css` ด้วย semantic tokens ของ Tailwind v4 `@theme` (`ink-*`, `surface-*`, `line-*`, `brand-*`, `status-*`)

| รายการ | ค่าที่ใช้ |
| :--- | :--- |
| สีแบรนด์ | Signal Orange (`--color-brand-600: #ea580c`) |
| พื้นผิวโหมดมืด | Anodized Carbon (`#111317` / `#181B22`) ผ่าน `html[data-theme="dark"]` |
| ฟอนต์ Sans | Plus Jakarta Sans + IBM Plex Sans Thai |
| ฟอนต์ Mono | JetBrains Mono (ราคา, รหัสต่างๆ) |

คอมโพเนนต์ส่วนกลางใช้ semantic tokens จึงสลับโหมดสว่างและโหมดมืดได้โดยไม่ต้องแก้โค้ดของคอมโพเนนต์

## โครงร่างระหว่างโหลด (Loading skeletons)

ระหว่างรอข้อมูล หน้าเว็บจะแสดงรูปทรงสีเทาตามเลย์เอาต์ของเนื้อหาจริง เมื่อข้อมูลมาถึง หน้าจึงขยับน้อย

| ชิ้นส่วน | การใช้งาน |
| :--- | :--- |
| `BaseSkeleton` | รูปทรงสีเทาหนึ่งชิ้น ผู้เรียกใช้กำหนดขนาดเอง: `class="h-4 w-1/2"` |
| `SkeletonRegion` | ครอบรูปทรงทั้งหมด โปรแกรมอ่านหน้าจอจะอ่าน `label` และข้ามรูปทรง |
| `SkeletonRows`, `SkeletonStatCards` | รายการ และการ์ดตัวเลขสี่ใบของหน้าผู้ขายและผู้ดูแล |
| `AppStartSkeleton` | `App.vue` แสดงจนกว่าเราเตอร์จะเปิดหน้าแรกเสร็จ |

โครงร่างของแต่ละหน้าอยู่ในฟีเจอร์ของหน้านั้น เช่น `ProductGridSkeleton.vue` อยู่ใน `catalog` ให้เริ่มด้วย `isLoading = ref(true)` เพราะถ้าเริ่มด้วย `false` หน้าจะแสดงข้อความ "ไม่มีรายการ" แวบหนึ่งก่อนเริ่มส่งคำขอ รูปทรงจะหยุดกะพริบสำหรับผู้ที่ตั้งค่าระบบให้ลดการเคลื่อนไหว

## แถบสลับบัญชีด่วนสำหรับนักพัฒนา (Dev quick switch)

`DevQuickSwitchBar.vue` (แสดงเฉพาะโหมดพัฒนา) ช่วยให้เข้าสู่ระบบเป็น Guest, Buyer 1, Seller 1 หรือ Admin ได้ในคลิกเดียว โดยใช้บัญชีตัวอย่างที่สร้างไว้ตอน seed

## วิธีตรวจสอบ

จากโฟลเดอร์ `frontend/` ให้รัน `npm run test:unit -- guards` ผลลัพธ์ของการทดสอบคอมโพเนนต์หรือ composable ที่เลือกควรผ่านทั้งหมด

ที่เกี่ยวข้อง · [การโหลดเส้นทางและ Guards](../architecture/navigation.md)

---

ก่อนหน้า · [การสื่อสารข้ามโมดูล](../architecture/cross-module-communication.md) · ถัดไป · [การโหลดเส้นทางและ Guards](../architecture/navigation.md)
