import type { CartView, GuestCartLine } from '../entities/cart'

export interface CartRepository {
  getAuthenticatedCart(): Promise<CartView>
  previewGuestCart(lines: readonly GuestCartLine[]): Promise<CartView>
  upsertAuthenticatedItem(skuId: string, quantity: number): Promise<CartView>
  removeAuthenticatedItem(skuId: string): Promise<CartView>
  clearAuthenticatedCart(): Promise<void>
  mergeGuestCart(lines: readonly GuestCartLine[]): Promise<CartView>
  readGuestLines(): readonly GuestCartLine[]
  writeGuestLines(lines: readonly GuestCartLine[]): void
  clearGuestLines(): void
}
