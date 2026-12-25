import { describe, expect, it } from 'vitest'
import { formatSatangToThb, parseThbToSatang } from '@/core/format/money'
import { CatalogMapper } from './catalog.mapper'

describe('Phase 2 Money & CatalogMapper', () => {
  it('converts THB <-> integer satang without floating-point drift', () => {
    expect(parseThbToSatang('19.99')).toBe(1999)
    expect(parseThbToSatang(12900)).toBe(1_290_000)
    expect(formatSatangToThb(1_290_000)).toContain('12,900.00')
  })

  it('maps snake_case product detail + JSONB SKU DTOs into camelCase entities', () => {
    const entity = CatalogMapper.toProductDetail({
      id: '0195b8e0-1111-7000-8000-000000000001',
      store_id: '0195b8e0-2222-7000-8000-000000000002',
      store_name: 'Bangkok Audio Lab',
      category_id: '0195b8e0-3333-7000-8000-000000000003',
      category_name: 'Audio',
      category_slug: 'audio',
      name: 'Planar Headphones X1',
      slug: 'planar-headphones-x1',
      description: 'Hi-Fi open-back',
      status: 'active',
      min_price_satang: 1_290_000,
      skus: [
        {
          id: '0195b8e0-4444-7000-8000-000000000004',
          sku_code: 'PLANAR-X1-BLK',
          price_satang: 1_290_000,
          attributes: { color: 'Black', cable: '4.4mm' },
          is_active: true,
          available_qty: 8,
        },
      ],
      created_at: '2026-12-23T06:00:00Z',
      version: 1,
      updated_at: '2026-12-23T06:00:00Z',
    })

    expect(entity.storeName).toBe('Bangkok Audio Lab')
    expect(entity.minPriceSatang).toBe(1_290_000)
    expect(entity.skus[0]?.skuCode).toBe('PLANAR-X1-BLK')
    expect(entity.skus[0]?.availableQty).toBe(8)
    expect(entity.skus[0]?.attributes).toEqual({ color: 'Black', cable: '4.4mm' })
  })
})
