import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, expect, it } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { EMPTY_CART_VIEW, type CartView } from '../../domain/entities/cart'
import type { CartRepository } from '../../domain/repositories/cart-repository'
import { useCartStore } from '../stores/cart.store'
import CartPage from './CartPage.vue'

let answer: (cart: CartView) => void

beforeEach(() => {
  setActivePinia(createPinia())
  setContainerForTests(
    createAppDependencies({
      cartRepository: {
        readGuestLines: () => [{ skuId: 'sku-1', quantity: 1 }],
        previewGuestCart: () => new Promise<CartView>((resolve) => (answer = resolve)),
      } as unknown as CartRepository,
    }),
  )
})

it('says the cart is empty only after the server said so', async () => {
  const page = mount(CartPage, { global: { stubs: { RouterLink: true } } })
  await flushPromises()
  expect(page.get('[role="status"]').text()).toBe('Loading your cart...')
  expect(page.text()).not.toContain('Your cart is empty')

  answer(EMPTY_CART_VIEW)
  await flushPromises()
  expect(page.find('[role="status"]').exists()).toBe(false)
  expect(page.text()).toContain('Your cart is empty')
})

it('keeps the cart on screen while it is checked again', async () => {
  const page = mount(CartPage, { global: { stubs: { RouterLink: true } } })
  await flushPromises()
  answer(EMPTY_CART_VIEW)
  await flushPromises()

  void useCartStore().loadCart()
  await flushPromises()
  expect(page.find('[role="status"]').exists()).toBe(false)
})
