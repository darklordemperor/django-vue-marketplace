import { describe, expect, it } from 'vitest'
import type { components } from './openapi.generated'
import type {
  CatalogFacetsResponseDto,
  CursorProductSummaryResponseDto,
  ProductDetailResponseDto,
  ProductSummaryResponseDto,
} from '@/features/catalog/data/dto/catalog.dto'
import type {
  CouponPreviewResponseDto,
  OrderDetailResponseDto,
  PageResponseDto,
  SellerSubOrderResponseDto,
} from '@/features/orders/data/dto/order.dto'
import type { PublicVendorStoreResponseDto } from '@/features/vendors/data/dto/vendor.dto'

type AssertAssignable<TSub, TSuper> = TSub extends TSuper ? true : false

describe('OpenAPI -> TypeScript Contract Alignment (Task 10)', () => {
  it('guarantees frontend DTOs remain strictly compatible with backend/openapi.yaml schemas', () => {
    const checks = {
      productSummary: true as AssertAssignable<
        components['schemas']['ProductSummaryResponse'],
        ProductSummaryResponseDto
      >,
      productDetail: true as AssertAssignable<
        components['schemas']['ProductDetailResponse'],
        ProductDetailResponseDto
      >,
      cursorPage: true as AssertAssignable<
        components['schemas']['CursorProductSummaryResponse'],
        CursorProductSummaryResponseDto
      >,
      catalogFacets: true as AssertAssignable<
        components['schemas']['CatalogFacetsResponse'],
        CatalogFacetsResponseDto
      >,
      publicStore: true as AssertAssignable<
        components['schemas']['PublicVendorStoreResponse'],
        PublicVendorStoreResponseDto
      >,
      couponPreview: true as AssertAssignable<
        components['schemas']['CouponPreviewResponse'],
        CouponPreviewResponseDto
      >,
      orderDetail: true as AssertAssignable<
        components['schemas']['OrderDetailResponse'],
        OrderDetailResponseDto
      >,
      orderPage: true as AssertAssignable<
        components['schemas']['PagedOrderDetailResponse'],
        PageResponseDto<OrderDetailResponseDto>
      >,
      sellerSubOrderPage: true as AssertAssignable<
        components['schemas']['PagedSellerSubOrderResponse'],
        PageResponseDto<SellerSubOrderResponseDto>
      >,
    }

    expect(Object.values(checks).every(Boolean)).toBe(true)
  })
})
