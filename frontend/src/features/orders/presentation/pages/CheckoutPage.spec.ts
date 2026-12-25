import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type { SavedShippingAddress } from '@/features/auth/domain/entities/address'
import type { AddressRepository } from '@/features/auth/domain/repositories/address-repository'
import type { CartRepository } from '@/features/cart/domain/repositories/cart-repository'
import CheckoutPage from './CheckoutPage.vue'

it('shows the form only when the cart and the addresses are there', async () => {
  let failAddresses!: () => void
  setActivePinia(createPinia())
  setContainerForTests(
    createAppDependencies({
      cartRepository: {
        readGuestLines: () => [{ skuId: 'sku-1', quantity: 1 }],
        previewGuestCart: async () => ({
          totalItems: 1,
          subtotalSatang: 50_000,
          shippingFeeSatang: 0,
          totalSatang: 50_000,
          vendorGroups: [],
          items: [],
        }),
      } as unknown as CartRepository,
      addressRepository: {
        listAddresses: () =>
          new Promise<SavedShippingAddress[]>((_, reject) => (failAddresses = () => reject(new Error()))),
      } as unknown as AddressRepository,
    }),
  )
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/', component: CheckoutPage }],
  })
  const page = mount(CheckoutPage, { global: { plugins: [router] } })
  await flushPromises()
  expect(page.get('[role="status"]').text()).toBe('Loading checkout...')
  expect(page.find('form').exists()).toBe(false)

  // Without saved addresses the buyer can still type one
  failAddresses()
  await flushPromises()
  expect(page.find('[role="status"]').exists()).toBe(false)
  expect(page.get('form').text()).toContain('500')
})
