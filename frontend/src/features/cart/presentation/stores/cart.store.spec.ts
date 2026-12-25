import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { EMPTY_CART_VIEW, type CartView, type GuestCartLine } from '../../domain/entities/cart'
import type { CartRepository } from '../../domain/repositories/cart-repository'
import { useCartStore } from './cart.store'

class FakeCartRepository implements CartRepository {
  public guestLines: GuestCartLine[] = []
  public serverQuantities = new Map<string, number>()
  public mergeCalled = false

  private buildView(source: ReadonlyMap<string, number>): CartView {
    if (source.size === 0) return EMPTY_CART_VIEW
    const items = [...source.entries()].map(([skuId, quantity]) => ({
      skuId,
      productId: 'prod-1',
      storeId: 'store-1',
      storeName: 'Alpha Store',
      productName: 'OLED Monitor',
      productSlug: 'oled-monitor',
      skuCode: 'OLED-27',
      attributes: { size: '27-inch' },
      unitPriceSatang: 1_000_000,
      quantity,
      availableQty: 10,
      lineTotalSatang: 1_000_000 * quantity,
      isStockSufficient: true,
    }))
    const subtotalSatang = items.reduce((acc, i) => acc + i.lineTotalSatang, 0)
    return {
      totalItems: items.reduce((acc, i) => acc + i.quantity, 0),
      subtotalSatang,
      shippingFeeSatang: 0,
      totalSatang: subtotalSatang,
      vendorGroups: [
        {
          storeId: 'store-1',
          storeName: 'Alpha Store',
          subtotalSatang,
          shippingFeeSatang: 0,
          items,
        },
      ],
      items,
    }
  }

  async getAuthenticatedCart(): Promise<CartView> {
    return this.buildView(this.serverQuantities)
  }

  async previewGuestCart(lines: readonly GuestCartLine[]): Promise<CartView> {
    return this.buildView(new Map(lines.map((l) => [l.skuId, l.quantity])))
  }

  async upsertAuthenticatedItem(skuId: string, quantity: number): Promise<CartView> {
    this.serverQuantities.set(skuId, quantity)
    return this.buildView(this.serverQuantities)
  }

  async removeAuthenticatedItem(skuId: string): Promise<CartView> {
    this.serverQuantities.delete(skuId)
    return this.buildView(this.serverQuantities)
  }

  async clearAuthenticatedCart(): Promise<void> {
    this.serverQuantities.clear()
  }

  async mergeGuestCart(lines: readonly GuestCartLine[]): Promise<CartView> {
    this.mergeCalled = true
    for (const line of lines) {
      this.serverQuantities.set(
        line.skuId,
        (this.serverQuantities.get(line.skuId) ?? 0) + line.quantity,
      )
    }
    return this.buildView(this.serverQuantities)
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

describe('useCartStore (Guest Browser Cart -> Server Cart Merge)', () => {
  let fakeCartRepo: FakeCartRepository

  beforeEach(() => {
    setActivePinia(createPinia())
    fakeCartRepo = new FakeCartRepository()
    setContainerForTests(createAppDependencies({ cartRepository: fakeCartRepo }))
  })

  it('stores items locally while guest and merges + clears guest storage on auth', async () => {
    const authStore = useAuthStore()
    const cartStore = useCartStore()

    // 1. Guest adds 2 units -> stored in guestLines & previewed
    await cartStore.addItem('sku-oled-1', 2)
    expect(fakeCartRepo.guestLines).toEqual([{ skuId: 'sku-oled-1', quantity: 2 }])
    expect(cartStore.totalItems).toBe(2)

    // 2. Simulate user already had 1 unit in server cart, then signs in
    fakeCartRepo.serverQuantities.set('sku-oled-1', 1)
    authStore.currentUser = {
      id: 'u-1',
      email: 'buyer@shop.local',
      fullName: 'Buyer',
      role: 'customer',
      isActive: true,
      createdAt: '2026-12-23T07:00:00Z',
      isEmailVerified: true,
    }

    await cartStore.mergeAfterAuth()
    expect(fakeCartRepo.mergeCalled).toBe(true)
    expect(fakeCartRepo.guestLines).toEqual([])
    expect(cartStore.totalItems).toBe(3)
    expect(cartStore.subtotalSatang).toBe(3_000_000)
  })
})
