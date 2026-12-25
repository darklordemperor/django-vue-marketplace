import type { HttpClient } from '@/core/http/http-client'
import type {
  CartItem,
  CartVendorGroup,
  CartView,
  GuestCartLine,
} from '../../domain/entities/cart'
import type { CartRepository } from '../../domain/repositories/cart-repository'
import type {
  CartItemResponseDto,
  CartVendorGroupResponseDto,
  CartViewResponseDto,
} from '../dto/cart.dto'

const GUEST_CART_KEY = 'dvm_guest_cart_v1'

export const CartMapper = {
  toItem(dto: CartItemResponseDto): CartItem {
    return {
      skuId: dto.sku_id,
      productId: dto.product_id,
      storeId: dto.store_id,
      storeName: dto.store_name,
      productName: dto.product_name,
      productSlug: dto.product_slug,
      skuCode: dto.sku_code,
      attributes: { ...dto.attributes },
      unitPriceSatang: dto.unit_price_satang,
      quantity: dto.quantity,
      availableQty: dto.available_qty,
      lineTotalSatang: dto.line_total_satang,
      isStockSufficient: dto.is_stock_sufficient,
    }
  },

  toVendorGroup(dto: CartVendorGroupResponseDto): CartVendorGroup {
    return {
      storeId: dto.store_id,
      storeName: dto.store_name,
      subtotalSatang: dto.subtotal_satang,
      shippingFeeSatang: dto.shipping_fee_satang,
      items: dto.items.map(CartMapper.toItem),
    }
  },

  toCartView(dto: CartViewResponseDto): CartView {
    return {
      totalItems: dto.total_items,
      subtotalSatang: dto.subtotal_satang,
      shippingFeeSatang: dto.shipping_fee_satang,
      totalSatang: dto.total_satang,
      vendorGroups: dto.vendor_groups.map(CartMapper.toVendorGroup),
      items: dto.items.map(CartMapper.toItem),
    }
  },
}

export class CartRepositoryImpl implements CartRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async getAuthenticatedCart(): Promise<CartView> {
    const dto = await this.http.request<CartViewResponseDto>('/cart/')
    return CartMapper.toCartView(dto)
  }

  async previewGuestCart(lines: readonly GuestCartLine[]): Promise<CartView> {
    const dto = await this.http.request<CartViewResponseDto>('/cart/preview/', {
      method: 'POST',
      skipAuth: true,
      body: {
        lines: lines.map((l) => ({ sku_id: l.skuId, quantity: l.quantity })),
      },
    })
    return CartMapper.toCartView(dto)
  }

  async upsertAuthenticatedItem(skuId: string, quantity: number): Promise<CartView> {
    const dto = await this.http.request<CartViewResponseDto>('/cart/items/', {
      method: 'PUT',
      body: { sku_id: skuId, quantity },
    })
    return CartMapper.toCartView(dto)
  }

  async removeAuthenticatedItem(skuId: string): Promise<CartView> {
    const dto = await this.http.request<CartViewResponseDto>(`/cart/items/${skuId}/`, {
      method: 'DELETE',
    })
    return CartMapper.toCartView(dto)
  }

  async clearAuthenticatedCart(): Promise<void> {
    await this.http.request<void>('/cart/', { method: 'DELETE' })
  }

  async mergeGuestCart(lines: readonly GuestCartLine[]): Promise<CartView> {
    const dto = await this.http.request<CartViewResponseDto>('/cart/merge/', {
      method: 'POST',
      body: {
        lines: lines.map((l) => ({ sku_id: l.skuId, quantity: l.quantity })),
      },
    })
    return CartMapper.toCartView(dto)
  }

  readGuestLines(): readonly GuestCartLine[] {
    try {
      const raw = localStorage.getItem(GUEST_CART_KEY)
      if (!raw) return []
      const parsed = JSON.parse(raw) as GuestCartLine[]
      return Array.isArray(parsed)
        ? parsed.filter((x) => typeof x.skuId === 'string' && x.quantity > 0)
        : []
    } catch {
      return []
    }
  }

  writeGuestLines(lines: readonly GuestCartLine[]): void {
    localStorage.setItem(GUEST_CART_KEY, JSON.stringify(lines))
  }

  clearGuestLines(): void {
    localStorage.removeItem(GUEST_CART_KEY)
  }
}
