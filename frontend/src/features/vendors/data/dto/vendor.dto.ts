import type { VendorStatus } from '../../domain/entities/vendor'

export interface VendorStoreResponseDto {
  id: string
  owner_user_id: string
  store_name: string
  slug: string
  description: string
  status: VendorStatus
  rejection_reason: string
  created_at: string
  updated_at: string
}

export interface PublicVendorStoreResponseDto {
  id: string
  store_name: string
  slug: string
  description: string
  active_product_count: number
  created_at: string
}
