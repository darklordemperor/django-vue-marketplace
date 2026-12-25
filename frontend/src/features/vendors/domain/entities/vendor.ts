export type VendorStatus = 'pending' | 'approved' | 'suspended'
export type VendorReviewAction = 'approve' | 'suspend'

export interface VendorStore {
  readonly id: string
  readonly ownerUserId: string
  readonly storeName: string
  readonly slug: string
  readonly description: string
  readonly status: VendorStatus
  readonly rejectionReason: string
  readonly createdAt: string
  readonly updatedAt: string
  readonly shippingFeeSatang: number
  /** Orders of at least this much ship for free; null means the fee always applies. */
  readonly freeShippingFromSatang: number | null
}

export interface ApplyVendorInput {
  readonly storeName: string
  readonly slug?: string
  readonly description: string
}

export interface EditStoreInput {
  readonly storeName: string
  readonly description: string
  readonly shippingFeeSatang: number
  readonly freeShippingFromSatang: number | null
}

export interface PublicVendorStore {
  readonly id: string
  readonly storeName: string
  readonly slug: string
  readonly description: string
  readonly activeProductCount: number
  readonly shippingFeeSatang: number
  /** Orders of at least this much ship for free; null means the fee always applies. */
  readonly freeShippingFromSatang: number | null
  readonly createdAt: string
}
