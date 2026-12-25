import { AppError } from '@/core/error/app-error'
import type { HttpClient } from '@/core/http/http-client'
import type {
  ApplyVendorInput,
  EditStoreInput,
  PublicVendorStore,
  VendorReviewAction,
  VendorStatus,
  VendorStore,
} from '../../domain/entities/vendor'
import type { VendorRepository } from '../../domain/repositories/vendor-repository'
import type { PublicVendorStoreResponseDto, VendorStoreResponseDto } from '../dto/vendor.dto'
import { VendorMapper } from '../mappers/vendor.mapper'

export class VendorApiDataSource {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  apply(payload: {
    store_name: string
    slug?: string
    description: string
  }): Promise<VendorStoreResponseDto> {
    return this.http.request<VendorStoreResponseDto>('/vendors/apply/', {
      method: 'POST',
      body: payload,
    })
  }

  getMe(): Promise<VendorStoreResponseDto> {
    return this.http.request<VendorStoreResponseDto>('/vendors/me/')
  }

  editMe(payload: {
    store_name: string
    description: string
    shipping_fee_satang: number
    free_shipping_from_satang: number | null
  }): Promise<VendorStoreResponseDto> {
    return this.http.request<VendorStoreResponseDto>('/vendors/me/', {
      method: 'PUT',
      body: payload,
    })
  }

  getPublicBySlug(slug: string): Promise<PublicVendorStoreResponseDto> {
    return this.http.request<PublicVendorStoreResponseDto>(
      `/vendors/stores/${encodeURIComponent(slug)}/`,
      { skipAuth: true },
    )
  }

  listAdmin(status?: VendorStatus): Promise<VendorStoreResponseDto[]> {
    const path = status ? `/vendors/admin/stores/?status=${status}` : '/vendors/admin/stores/'
    return this.http.request<VendorStoreResponseDto[]>(path)
  }

  review(
    storeId: string,
    payload: { action: VendorReviewAction; reason: string },
  ): Promise<VendorStoreResponseDto> {
    return this.http.request<VendorStoreResponseDto>(`/vendors/admin/stores/${storeId}/review/`, {
      method: 'POST',
      body: payload,
    })
  }
}

export class VendorRepositoryImpl implements VendorRepository {
  private readonly api: VendorApiDataSource

  constructor(api: VendorApiDataSource) {
    this.api = api
  }

  async applyForStore(input: ApplyVendorInput): Promise<VendorStore> {
    const dto = await this.api.apply({
      store_name: input.storeName,
      slug: input.slug,
      description: input.description,
    })
    return VendorMapper.toEntity(dto)
  }

  async getMyStore(): Promise<VendorStore | null> {
    try {
      const dto = await this.api.getMe()
      return VendorMapper.toEntity(dto)
    } catch (err) {
      if (err instanceof AppError && err.status === 404) {
        return null
      }
      throw err
    }
  }

  async editMyStore(input: EditStoreInput): Promise<VendorStore> {
    const dto = await this.api.editMe({
      store_name: input.storeName,
      description: input.description,
      shipping_fee_satang: input.shippingFeeSatang,
      free_shipping_from_satang: input.freeShippingFromSatang,
    })
    return VendorMapper.toEntity(dto)
  }

  async getPublicStoreBySlug(slug: string): Promise<PublicVendorStore> {
    const dto = await this.api.getPublicBySlug(slug)
    return {
      id: dto.id,
      storeName: dto.store_name,
      slug: dto.slug,
      description: dto.description,
      activeProductCount: dto.active_product_count,
      shippingFeeSatang: dto.shipping_fee_satang,
      freeShippingFromSatang: dto.free_shipping_from_satang,
      createdAt: dto.created_at,
    }
  }

  async listAdminStores(status?: VendorStatus): Promise<readonly VendorStore[]> {
    const dtos = await this.api.listAdmin(status)
    return dtos.map(VendorMapper.toEntity)
  }

  async reviewStore(
    storeId: string,
    action: VendorReviewAction,
    reason = '',
  ): Promise<VendorStore> {
    const dto = await this.api.review(storeId, { action, reason })
    return VendorMapper.toEntity(dto)
  }
}
