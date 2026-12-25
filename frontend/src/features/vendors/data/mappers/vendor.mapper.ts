import type { VendorStore } from '../../domain/entities/vendor'
import type { VendorStoreResponseDto } from '../dto/vendor.dto'

export const VendorMapper = {
  toEntity(dto: VendorStoreResponseDto): VendorStore {
    return {
      id: dto.id,
      ownerUserId: dto.owner_user_id,
      storeName: dto.store_name,
      slug: dto.slug,
      description: dto.description,
      status: dto.status,
      rejectionReason: dto.rejection_reason,
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
      shippingFeeSatang: dto.shipping_fee_satang,
      freeShippingFromSatang: dto.free_shipping_from_satang,
    }
  },
}
