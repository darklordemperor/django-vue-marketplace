import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { CartRepository } from '@/features/cart/domain/repositories/cart-repository'
import {
  EMPTY_CART_VIEW,
  type CartView,
  type GuestCartLine,
} from '@/features/cart/domain/entities/cart'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import type { NotificationFeed } from '@/features/notifications/domain/entities/notification'
import type { NotificationRepository } from '@/features/notifications/domain/repositories/notification-repository'
import StorefrontLayout from './StorefrontLayout.vue'

class StubNotificationRepository implements NotificationRepository {
  async getFeed(): Promise<NotificationFeed> {
    return { unreadCount: 0, items: [] }
  }
  async markRead(): Promise<void> {}
  async markAllRead(): Promise<number> {
    return 0
  }

  async waitForNews(): Promise<boolean> {
    return false
  }
}

class StubCartRepository implements CartRepository {
  public currentCart: CartView = EMPTY_CART_VIEW
  private guestLines: GuestCartLine[] = []

  async getAuthenticatedCart(): Promise<CartView> {
    return this.currentCart
  }

  async previewGuestCart(): Promise<CartView> {
    return this.currentCart
  }

  async upsertAuthenticatedItem(): Promise<CartView> {
    return this.currentCart
  }

  async removeAuthenticatedItem(): Promise<CartView> {
    return this.currentCart
  }

  async clearAuthenticatedCart(): Promise<void> {}

  async mergeGuestCart(): Promise<CartView> {
    return this.currentCart
  }

  readGuestLines(): readonly GuestCartLine[] {
    return this.guestLines
  }

  writeGuestLines(lines: readonly GuestCartLine[]): void {
    this.guestLines = [...lines]
  }

  clearGuestLines(): void {
    this.guestLines = []
  }
}

describe('StorefrontLayout & DevQuickSwitchBar UX', () => {
  let cartRepo: StubCartRepository

  beforeEach(() => {
    sessionStorage.clear()
    setActivePinia(createPinia())
    cartRepo = new StubCartRepository()
    setContainerForTests(
      createAppDependencies({
        cartRepository: cartRepo,
        notificationRepository: new StubNotificationRepository(),
      }),
    )
  })

  async function mountAt(initialPath: string, preseedRole?: 'customer' | 'seller' | 'admin') {
    const authStore = useAuthStore()
    authStore.isInitialized = true
    if (preseedRole) {
      authStore.currentUser = {
        id: 'u-1',
        email: `${preseedRole}@marketplace.local`,
        fullName: `Demo ${preseedRole}`,
        role: preseedRole,
        isActive: true,
        createdAt: '2026-12-23T05:00:00Z',
        isEmailVerified: true,
      }
    }

    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        {
          path: '/',
          component: StorefrontLayout,
          children: [
            { path: '', component: { template: '<div>Home Content</div>' } },
            { path: 'cart', component: { template: '<div>Cart Content</div>' } },
            { path: 'orders', component: { template: '<div>Orders Content</div>' } },
            { path: 'auth/login', component: { template: '<div>Login Form</div>' } },
            { path: 'auth/register', component: { template: '<div>Register Form</div>' } },
          ],
        },
        { path: '/seller', component: { template: '<div>Seller Studio</div>' } },
        { path: '/admin', component: { template: '<div>Admin Portal</div>' } },
      ],
    })

    await router.push(initialPath)
    await router.isReady()

    const wrapper = mount({ template: '<RouterView />' }, {
      global: { plugins: [router] },
    })
    await flushPromises()
    return { wrapper, router }
  }

  it('renders clean Cart button without "(0)" when empty and shows numeric badge pill only when totalItems > 0', async () => {
    const { wrapper } = await mountAt('/', 'customer')

    const cartLink = wrapper.find('a[href="/cart"]')
    expect(cartLink.exists()).toBe(true)
    expect(cartLink.text()).toBe('Cart')
    expect(cartLink.text()).not.toContain('(')
    expect(wrapper.find('[data-testid="cart-count-badge"]').exists()).toBe(false)

    // Populate cart with 3 items
    const cartStore = useCartStore()
    cartStore.cartView = {
      items: [],
      vendorGroups: [],
      totalItems: 3,
      subtotalSatang: 99000,
      shippingFeeSatang: 0,
      totalSatang: 99000,
    }
    await flushPromises()

    const badge = wrapper.find('[data-testid="cart-count-badge"]')
    expect(badge.exists()).toBe(true)
    expect(badge.text()).toBe('3')
    expect(cartLink.text()).not.toContain('(')
  })

  it('hides Cart button on /auth/login and when signed in as admin or seller', async () => {
    const loginView = await mountAt('/auth/login')
    expect(loginView.wrapper.find('a[href="/cart"]').exists()).toBe(false)
    loginView.wrapper.unmount()

    const adminView = await mountAt('/', 'admin')
    expect(adminView.wrapper.find('a[href="/cart"]').exists()).toBe(false)
    adminView.wrapper.unmount()

    const sellerView = await mountAt('/', 'seller')
    expect(sellerView.wrapper.find('a[href="/cart"]').exists()).toBe(false)
    sellerView.wrapper.unmount()
  })

  it('labels dev toolbar explicitly as DEV AUTO-LOGIN and allows collapsing/restoring it', async () => {
    const { wrapper } = await mountAt('/')

    expect(wrapper.text()).toContain('DEV AUTO-LOGIN')

    const hideBtn = wrapper.find('button[aria-label="Hide dev auto-login bar"]')
    expect(hideBtn.exists()).toBe(true)
    await hideBtn.trigger('click')

    expect(wrapper.find('button[aria-label="Hide dev auto-login bar"]').exists()).toBe(false)
    const showBtn = wrapper.find('button[aria-label="Show dev auto-login bar"]')
    expect(showBtn.exists()).toBe(true)

    await showBtn.trigger('click')
    expect(wrapper.find('button[aria-label="Hide dev auto-login bar"]').exists()).toBe(true)
  })
})
