import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import type { OrderDetail, Page } from '../../domain/entities/order'
import type { OrderRepository } from '../../domain/repositories/order-repository'
import BuyerOrdersPage from './BuyerOrdersPage.vue'

function makeOrder(n: number): OrderDetail {
  return {
    id: `order-${n}`,
    orderNumber: `ORD-${n}`,
    buyerUserId: 'buyer-1',
    status: 'paid',
    totalSatang: 100_000,
    couponCode: '',
    discountSatang: 0,
    shippingFeeSatang: 0,
    currency: 'THB',
    shippingAddress: {
      recipientName: 'Buyer',
      phone: '0800000000',
      addressLine: '1 Road',
      province: 'Bangkok',
      postalCode: '10110',
    },
    idempotencyKey: `key-${n}`,
    reservationExpiresAt: '2026-12-25T00:00:00Z',
    subOrders: [],
    createdAt: '2026-12-25T00:00:00Z',
    updatedAt: '2026-12-25T00:00:00Z',
  }
}

const listBuyerOrders = vi.fn<OrderRepository['listBuyerOrders']>()

async function mountAt(url: string): Promise<{ wrapper: VueWrapper; router: Router }> {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/orders', component: BuyerOrdersPage },
      { path: '/orders/:id', component: { template: '<div />' } },
    ],
  })
  await router.push(url)
  const wrapper = mount(BuyerOrdersPage, { global: { plugins: [router] } })
  await flushPromises()
  return { wrapper, router }
}

function buttonNamed(wrapper: VueWrapper, name: string) {
  return wrapper.findAll('button').find((b) => b.text() === name)!
}

describe('BuyerOrdersPage pagination', () => {
  beforeEach(() => {
    listBuyerOrders.mockReset()
    listBuyerOrders.mockImplementation(
      async (page = 1): Promise<Page<OrderDetail>> => ({
        items: [makeOrder(page)],
        totalCount: 3,
        page,
        pageSize: 1,
        totalPages: 3,
      }),
    )
    setContainerForTests(
      createAppDependencies({ orderRepository: { listBuyerOrders } as unknown as OrderRepository }),
    )
  })

  it('opens the page in the URL and moves with Next, keeping the URL in step', async () => {
    const { wrapper, router } = await mountAt('/orders?page=2')
    expect(listBuyerOrders).toHaveBeenLastCalledWith(2)
    expect(wrapper.text()).toContain('ORD-2')

    await buttonNamed(wrapper, 'Next').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.query.page).toBe('3')
    expect(wrapper.text()).toContain('ORD-3')
    expect(buttonNamed(wrapper, 'Next').attributes('disabled')).toBeDefined()
  })

  it('shows the error instead of claiming there are no orders when loading fails', async () => {
    listBuyerOrders.mockRejectedValue(
      new AppError({ code: 'network_error', message: 'Server unreachable', status: 0 }),
    )
    const { wrapper } = await mountAt('/orders')

    expect(wrapper.get('[role="alert"]').text()).toBe('Server unreachable')
    expect(wrapper.text()).not.toContain('not placed any orders')
  })
})
