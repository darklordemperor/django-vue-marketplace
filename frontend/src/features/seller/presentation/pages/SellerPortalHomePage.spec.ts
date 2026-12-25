import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type { CatalogRepository } from '@/features/catalog/domain/repositories/catalog-repository'
import type { InventoryRepository } from '@/features/inventory/domain/repositories/inventory-repository'
import type { OrderRepository } from '@/features/orders/domain/repositories/order-repository'
import type { PayoutRepository } from '@/features/payouts/domain/repositories/payout-repository'
import type { VendorStatus } from '@/features/vendors/domain/entities/vendor'
import type { VendorRepository } from '@/features/vendors/domain/repositories/vendor-repository'
import SellerPortalHomePage from './SellerPortalHomePage.vue'

const listSellerProducts = vi.fn(async () => [])

async function openStudio(status: VendorStatus): Promise<string> {
  listSellerProducts.mockClear()
  setContainerForTests(
    createAppDependencies({
      vendorRepository: {
        getMyStore: async () => ({
          id: 'store-1',
          storeName: 'Alpha Store',
          description: '',
          status,
          rejectionReason: 'Too many complaints',
          shippingFeeSatang: 0,
          freeShippingFromSatang: null,
        }),
      } as unknown as VendorRepository,
      catalogRepository: {
        listSellerProducts,
        listCategories: async () => [],
        listSellerImportJobs: async () => [],
      } as unknown as CatalogRepository,
      inventoryRepository: {
        listSellerStockItems: async () => [],
      } as unknown as InventoryRepository,
      orderRepository: {
        listSellerSubOrders: async () => ({
          items: [],
          totalCount: 0,
          page: 1,
          pageSize: 10,
          totalPages: 0,
        }),
        getSellerAnalytics: async () => null,
        listSellerDisputes: async () => [],
      } as unknown as OrderRepository,
      payoutRepository: {
        getSellerWallet: async () => ({
          grossEarnedSatang: 0,
          platformFeesSatang: 0,
          clawbacksSatang: 0,
          paidOutSatang: 0,
          pendingPayoutSatang: 0,
          heldSatang: 95_000,
          availableBalanceSatang: 0,
          entries: [],
          requests: [],
        }),
      } as unknown as PayoutRepository,
    }),
  )
  const page = mount(SellerPortalHomePage)
  await flushPromises()
  return page.text()
}

describe('SellerPortalHomePage', () => {
  it('shows a suspended shop only its orders and wallet, which the server still allows', async () => {
    const text = await openStudio('suspended')
    expect(text).toContain('Your shop is suspended: Too many complaints')
    expect(text).toContain('Incoming Seller Sub-Orders')
    expect(text).toContain('On Hold')
    expect(text).not.toContain('Request Payout')
    expect(text).not.toContain('Shop details')
    expect(listSellerProducts).not.toHaveBeenCalled()
  })

  it('shows an approved shop everything', async () => {
    const text = await openStudio('approved')
    expect(text).not.toContain('Your shop is suspended')
    expect(text).toContain('Request Payout')
    expect(text).toContain('Shop details')
    expect(listSellerProducts).toHaveBeenCalledOnce()
  })
})
