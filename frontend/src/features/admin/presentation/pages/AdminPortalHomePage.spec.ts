import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type { CatalogRepository } from '@/features/catalog/domain/repositories/catalog-repository'
import type { OrderRepository } from '@/features/orders/domain/repositories/order-repository'
import type { VendorStore } from '@/features/vendors/domain/entities/vendor'
import type { VendorRepository } from '@/features/vendors/domain/repositories/vendor-repository'
import AdminPortalHomePage from './AdminPortalHomePage.vue'

it('says there are no applications or payouts only after the server said so', async () => {
  let answer!: (stores: VendorStore[]) => void
  setActivePinia(createPinia())
  setContainerForTests(
    createAppDependencies({
      vendorRepository: {
        listAdminStores: () => new Promise<VendorStore[]>((resolve) => (answer = resolve)),
      } as unknown as VendorRepository,
      catalogRepository: { listCategories: async () => [] } as unknown as CatalogRepository,
      orderRepository: {
        getPlatformAdminAnalytics: async () => null,
        listAdminDisputes: async () => [],
      } as unknown as OrderRepository,
    }),
  )
  const page = mount(AdminPortalHomePage)
  await flushPromises()
  expect(page.get('[role="status"]').text()).toBe('Loading the control center...')
  expect(page.text()).not.toContain('No vendor applications submitted yet.')
  expect(page.text()).not.toContain('No seller payout requests yet.')

  answer([])
  await flushPromises()
  expect(page.find('[role="status"]').exists()).toBe(false)
  expect(page.text()).toContain('No vendor applications submitted yet.')
  expect(page.text()).toContain('No seller payout requests yet.')
})
