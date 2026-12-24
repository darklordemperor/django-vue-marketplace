import type { HttpClient } from '@/core/http/http-client'
import type { CreateSavedAddressInput, SavedShippingAddress } from '../../domain/entities/address'
import type { AddressRepository } from '../../domain/repositories/address-repository'

interface SavedAddressDto {
  id: string
  label: string
  recipient_name: string
  phone: string
  address_line: string
  district: string
  province: string
  postal_code: string
  is_default: boolean
  created_at: string
  updated_at: string
}

function toEntity(dto: SavedAddressDto): SavedShippingAddress {
  return {
    id: dto.id,
    label: dto.label,
    recipientName: dto.recipient_name,
    phone: dto.phone,
    addressLine: dto.address_line,
    district: dto.district,
    province: dto.province,
    postalCode: dto.postal_code,
    isDefault: dto.is_default,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

export class AddressRepositoryImpl implements AddressRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async listAddresses(): Promise<readonly SavedShippingAddress[]> {
    const dtos = await this.http.request<SavedAddressDto[]>('/auth/addresses/')
    return dtos.map(toEntity)
  }

  async createAddress(input: CreateSavedAddressInput): Promise<SavedShippingAddress> {
    const dto = await this.http.request<SavedAddressDto>('/auth/addresses/', {
      method: 'POST',
      body: {
        label: input.label,
        recipient_name: input.recipientName,
        phone: input.phone,
        address_line: input.addressLine,
        district: input.district ?? '',
        province: input.province,
        postal_code: input.postalCode,
        is_default: input.isDefault ?? false,
      },
    })
    return toEntity(dto)
  }

  async setDefaultAddress(addressId: string): Promise<SavedShippingAddress> {
    const dto = await this.http.request<SavedAddressDto>(`/auth/addresses/${addressId}/`, {
      method: 'PATCH',
      body: { is_default: true },
    })
    return toEntity(dto)
  }

  async deleteAddress(addressId: string): Promise<void> {
    await this.http.request<void>(`/auth/addresses/${addressId}/`, { method: 'DELETE' })
  }
}
