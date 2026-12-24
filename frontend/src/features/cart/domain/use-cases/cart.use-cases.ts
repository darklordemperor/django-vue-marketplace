import { EMPTY_CART_VIEW, type CartView } from '../entities/cart'
import type { CartRepository } from '../repositories/cart-repository'

export class LoadCartUseCase {
  private readonly repo: CartRepository

  constructor(repo: CartRepository) {
    this.repo = repo
  }

  async execute(isAuthenticated: boolean): Promise<CartView> {
    if (isAuthenticated) {
      return this.repo.getAuthenticatedCart()
    }
    const guestLines = this.repo.readGuestLines()
    if (guestLines.length === 0) {
      return EMPTY_CART_VIEW
    }
    return this.repo.previewGuestCart(guestLines)
  }
}

export class SetCartItemQtyUseCase {
  private readonly repo: CartRepository

  constructor(repo: CartRepository) {
    this.repo = repo
  }

  async execute(params: {
    isAuthenticated: boolean
    skuId: string
    quantity: number
  }): Promise<CartView> {
    const safeQty = Math.max(0, Math.min(99, Math.trunc(params.quantity)))
    if (params.isAuthenticated) {
      if (safeQty === 0) {
        return this.repo.removeAuthenticatedItem(params.skuId)
      }
      return this.repo.upsertAuthenticatedItem(params.skuId, safeQty)
    }

    const existing = [...this.repo.readGuestLines()]
    const next = existing.filter((line) => line.skuId !== params.skuId)
    if (safeQty > 0) {
      next.push({ skuId: params.skuId, quantity: safeQty })
    }
    this.repo.writeGuestLines(next)
    if (next.length === 0) {
      return EMPTY_CART_VIEW
    }
    return this.repo.previewGuestCart(next)
  }
}

export class MergeGuestCartOnAuthUseCase {
  private readonly repo: CartRepository

  constructor(repo: CartRepository) {
    this.repo = repo
  }

  async execute(): Promise<CartView> {
    const guestLines = this.repo.readGuestLines()
    if (guestLines.length === 0) {
      return this.repo.getAuthenticatedCart()
    }
    const merged = await this.repo.mergeGuestCart(guestLines)
    this.repo.clearGuestLines()
    return merged
  }
}
