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
}

export interface ApplyVendorInput {
  readonly storeName: string
  readonly slug?: string
  readonly description: string
}

export interface PublicVendorStore {
  readonly id: string
  readonly storeName: string
  readonly slug: string
  readonly description: string
  readonly activeProductCount: number
  readonly createdAt: string
}
