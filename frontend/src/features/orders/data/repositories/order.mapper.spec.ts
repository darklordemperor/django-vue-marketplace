import { describe, expect, it } from 'vitest'
import { OrderMapper } from './order.repository.impl'

describe('OrderMapper (Orders, Analytics & Expiry Sweep DTO -> Domain Entities)', () => {
  it('maps seller and admin analytics wire DTOs into camelCase Domain Entities', () => {
    const seller = OrderMapper.toSellerAnalytics({
      gross_paid_revenue_satang: 4_000_000,
      total_sub_orders: 2,
      awaiting_fulfillment_count: 1,
      shipped_count: 0,
      delivered_count: 0,
      cancelled_or_refunded_count: 1,
      total_skus: 1,
      total_available_units: 3,
      total_reserved_units: 0,
      low_stock_skus_count: 1,
      out_of_stock_skus_count: 0,
    })
    expect(seller.grossPaidRevenueSatang).toBe(4_000_000)
    expect(seller.lowStockSkusCount).toBe(1)

    const admin = OrderMapper.toAdminAnalytics({
      paid_gmv_satang: 4_000_000,
      total_orders_count: 2,
      paid_orders_count: 1,
      pending_payment_orders_count: 0,
      overdue_unpaid_orders_count: 0,
      cancelled_orders_count: 1,
      refunded_orders_count: 0,
      total_stores: 1,
      pending_stores_count: 0,
      approved_stores_count: 1,
      suspended_stores_count: 0,
      active_products_count: 1,
      active_categories_count: 1,
    })
    expect(admin.paidGmvSatang).toBe(4_000_000)
    expect(admin.approvedStoresCount).toBe(1)

    const sweep = OrderMapper.toSweepResult({
      expired_count: 1,
      expired_order_numbers: ['ORD-1234567890'],
    })
    expect(sweep).toEqual({
      expiredCount: 1,
      expiredOrderNumbers: ['ORD-1234567890'],
    })
  })
})
