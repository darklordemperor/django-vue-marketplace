export interface GuestCartLine {
  readonly skuId: string
  readonly quantity: number
}

export interface CartItem {
  readonly skuId: string
  readonly productId: string
  readonly storeId: string
  readonly storeName: string
  readonly productName: string
  readonly productSlug: string
  readonly skuCode: string
  readonly attributes: Readonly<Record<string, string>>
  readonly unitPriceSatang: number
  readonly quantity: number
  readonly availableQty: number
  readonly lineTotalSatang: number
  readonly isStockSufficient: boolean
}

export interface CartVendorGroup {
  readonly storeId: string
  readonly storeName: string
  readonly subtotalSatang: number
  readonly shippingFeeSatang: number
  readonly items: readonly CartItem[]
}

export interface CartView {
  readonly totalItems: number
  readonly subtotalSatang: number
  readonly shippingFeeSatang: number
  readonly totalSatang: number
  readonly vendorGroups: readonly CartVendorGroup[]
  readonly items: readonly CartItem[]
}

export const EMPTY_CART_VIEW: CartView = {
  totalItems: 0,
  subtotalSatang: 0,
  shippingFeeSatang: 0,
  totalSatang: 0,
  vendorGroups: [],
  items: [],
}
