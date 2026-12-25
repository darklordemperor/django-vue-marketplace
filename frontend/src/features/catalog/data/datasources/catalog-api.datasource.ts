import type { HttpClient } from '@/core/http/http-client'
import type { CatalogSearchFilter, ProductStatus } from '../../domain/entities/catalog'
import type {
  AutocompleteSuggestionResponseDto,
  CatalogFacetsResponseDto,
  CategoryResponseDto,
  CreateProductRequestDto,
  EditProductRequestDto,
  CursorProductSummaryResponseDto,
  PagedProductSummaryResponseDto,
  ProductDetailResponseDto,
  ProductImageResponseDto,
  WishlistEntryResponseDto,
} from '../dto/catalog.dto'

export class CatalogApiDataSource {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  listCategories(): Promise<CategoryResponseDto[]> {
    return this.http.request<CategoryResponseDto[]>('/catalog/categories/', { skipAuth: true })
  }

  createCategory(payload: { name: string; description?: string }): Promise<CategoryResponseDto> {
    return this.http.request<CategoryResponseDto>('/catalog/admin/categories/', {
      method: 'POST',
      body: payload,
    })
  }

  getFacets(categorySlug?: string): Promise<CatalogFacetsResponseDto> {
    const qs = categorySlug ? `?category=${encodeURIComponent(categorySlug)}` : ''
    return this.http.request<CatalogFacetsResponseDto>(`/catalog/facets/${qs}`, { skipAuth: true })
  }

  searchProducts(filter: CatalogSearchFilter): Promise<PagedProductSummaryResponseDto> {
    const params = new URLSearchParams()
    if (filter.query) params.set('q', filter.query)
    if (filter.categorySlug) params.set('category', filter.categorySlug)
    if (filter.storeSlug) params.set('store_slug', filter.storeSlug)
    if (filter.minPriceSatang !== undefined) {
      params.set('min_price_satang', String(filter.minPriceSatang))
    }
    if (filter.maxPriceSatang !== undefined) {
      params.set('max_price_satang', String(filter.maxPriceSatang))
    }
    if (filter.attributes) {
      for (const [k, v] of Object.entries(filter.attributes)) {
        if (k.trim() && v.trim()) {
          params.set(`attr_${k.trim()}`, v.trim())
        }
      }
    }
    if (filter.ordering) params.set('ordering', filter.ordering)
    if (filter.page) params.set('page', String(filter.page))
    if (filter.pageSize) params.set('page_size', String(filter.pageSize))

    const qs = params.toString()
    const path = qs ? `/catalog/products/?${qs}` : '/catalog/products/'
    return this.http.request<PagedProductSummaryResponseDto>(path, { skipAuth: true })
  }

  searchProductsCursor(
    filter: CatalogSearchFilter & { cursor?: string | null; limit?: number },
  ): Promise<CursorProductSummaryResponseDto> {
    const params = new URLSearchParams()
    if (filter.cursor) params.set('cursor', filter.cursor)
    if (filter.limit) params.set('limit', String(filter.limit))
    if (filter.query) params.set('q', filter.query)
    if (filter.categorySlug) params.set('category', filter.categorySlug)
    if (filter.storeSlug) params.set('store_slug', filter.storeSlug)
    if (filter.minPriceSatang !== undefined) {
      params.set('min_price_satang', String(filter.minPriceSatang))
    }
    if (filter.maxPriceSatang !== undefined) {
      params.set('max_price_satang', String(filter.maxPriceSatang))
    }
    if (filter.attributes) {
      for (const [k, v] of Object.entries(filter.attributes)) {
        if (k.trim() && v.trim()) {
          params.set(`attr_${k.trim()}`, v.trim())
        }
      }
    }
    const qs = params.toString()
    const path = qs ? `/catalog/products/cursor/?${qs}` : '/catalog/products/cursor/'
    return this.http.request<CursorProductSummaryResponseDto>(path, { skipAuth: true })
  }

  getProductBySlug(slug: string): Promise<ProductDetailResponseDto> {
    return this.http.request<ProductDetailResponseDto>(
      `/catalog/products/${encodeURIComponent(slug)}/`,
      { skipAuth: true },
    )
  }

  listSellerProducts(): Promise<ProductDetailResponseDto[]> {
    return this.http.request<ProductDetailResponseDto[]>('/catalog/seller/products/')
  }

  createSellerProduct(payload: CreateProductRequestDto): Promise<ProductDetailResponseDto> {
    return this.http.request<ProductDetailResponseDto>('/catalog/seller/products/', {
      method: 'POST',
      body: payload,
    })
  }

  editSellerProduct(
    productId: string,
    payload: EditProductRequestDto,
  ): Promise<ProductDetailResponseDto> {
    return this.http.request<ProductDetailResponseDto>(`/catalog/seller/products/${productId}/`, {
      method: 'PATCH',
      body: payload,
    })
  }

  updateSellerProductStatus(
    productId: string,
    status: ProductStatus,
  ): Promise<ProductDetailResponseDto> {
    return this.http.request<ProductDetailResponseDto>(
      `/catalog/seller/products/${productId}/status/`,
      {
        method: 'PATCH',
        body: { status },
      },
    )
  }

  uploadProductImage(
    productId: string,
    file: File,
    thumbnail: Blob | null,
    options?: { altText?: string; isPrimary?: boolean },
  ): Promise<ProductImageResponseDto> {
    const formData = new FormData()
    formData.append('image', file)
    if (thumbnail) formData.append('thumbnail', thumbnail, 'thumbnail')
    if (options?.altText) formData.append('alt_text', options.altText)
    if (options?.isPrimary !== undefined) formData.append('is_primary', String(options.isPrimary))
    return this.http.request<ProductImageResponseDto>(
      `/catalog/seller/products/${productId}/images/`,
      {
        method: 'POST',
        body: formData,
      },
    )
  }

  deleteProductImage(productId: string, imageId: string): Promise<void> {
    return this.http.request<void>(`/catalog/seller/products/${productId}/images/${imageId}/`, {
      method: 'DELETE',
    })
  }

  autocomplete(query: string, limit = 6): Promise<AutocompleteSuggestionResponseDto[]> {
    const params = new URLSearchParams({ q: query, limit: String(limit) })
    return this.http.request<AutocompleteSuggestionResponseDto[]>(
      `/catalog/autocomplete/?${params.toString()}`,
      { skipAuth: true },
    )
  }

  listWishlist(): Promise<WishlistEntryResponseDto[]> {
    return this.http.request<WishlistEntryResponseDto[]>('/catalog/wishlist/')
  }

  upsertWishlistItem(productId: string, notifyBackInStock = false): Promise<unknown> {
    return this.http.request<unknown>(`/catalog/wishlist/${productId}/`, {
      method: 'POST',
      body: { notify_back_in_stock: notifyBackInStock },
    })
  }

  removeWishlistItem(productId: string): Promise<void> {
    return this.http.request<void>(`/catalog/wishlist/${productId}/`, { method: 'DELETE' })
  }

  listSellerImportJobs(): Promise<
    Array<{
      id: string
      filename: string
      status: string
      total_rows: number
      imported_count: number
      failed_count: number
      row_errors: Array<{ row_number: number; sku_code: string; error: string }>
      created_at: string
    }>
  > {
    return this.http.request('/catalog/seller/imports/')
  }

  importSellerCsv(input: {
    file?: File
    filename?: string
    csvText?: string
  }): Promise<{
    id: string
    filename: string
    status: string
    total_rows: number
    imported_count: number
    failed_count: number
    row_errors: Array<{ row_number: number; sku_code: string; error: string }>
    created_at: string
  }> {
    if (input.file) {
      const formData = new FormData()
      formData.append('file', input.file)
      return this.http.request('/catalog/seller/imports/', {
        method: 'POST',
        body: formData,
      })
    }
    return this.http.request('/catalog/seller/imports/', {
      method: 'POST',
      body: {
        filename: input.filename ?? 'paste-import.csv',
        csv_text: input.csvText ?? '',
      },
    })
  }

  listActiveFlashSales(): Promise<
    Array<{
      id: string
      campaign_id: string
      campaign_name: string
      product_id: string
      product_name: string
      product_slug: string
      sku_id: string
      sku_code: string
      original_price_satang: number
      sale_price_satang: number
      discount_percent: number
      quota_limit: number
      sold_count: number
      remaining_quota: number
      per_user_limit: number
      starts_at: string
      ends_at: string
    }>
  > {
    return this.http.request('/catalog/flash-sales/active/', { skipAuth: true })
  }
}
