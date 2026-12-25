import type { ProductStatus } from '../../domain/entities/catalog'

export interface CategoryResponseDto {
  id: string
  name: string
  slug: string
  description: string
  is_active: boolean
  created_at: string
}

export interface ProductSkuResponseDto {
  id: string
  sku_code: string
  price_satang: number
  attributes: Record<string, string>
  is_active: boolean
  available_qty: number
}

export interface ProductImageResponseDto {
  id: string
  url: string
  thumbnail_url: string
  alt_text: string
  sort_order: number
  is_primary: boolean
  content_type: string
  byte_size: number
}

export interface AttributeFacetResponseDto {
  key: string
  values: string[]
}

export interface CatalogFacetsResponseDto {
  min_price_satang: number
  max_price_satang: number
  attributes: AttributeFacetResponseDto[]
}

export interface ProductSummaryResponseDto {
  id: string
  store_id: string
  store_name: string
  store_slug?: string
  category_id: string
  category_name: string
  category_slug: string
  name: string
  slug: string
  status: ProductStatus
  min_price_satang: number
  sku_count: number
  total_available_qty: number
  primary_image_url?: string | null
  created_at: string
}

export interface PagedProductSummaryResponseDto {
  items: ProductSummaryResponseDto[]
  total_count: number
  page: number
  page_size: number
  total_pages: number
}

export interface CursorProductSummaryResponseDto {
  items: ProductSummaryResponseDto[]
  next_cursor: string | null
  has_more: boolean
  page_size: number
}

export interface AutocompleteSuggestionResponseDto {
  id: string
  name: string
  slug: string
  category_name: string
  min_price_satang: number
}

export interface WishlistEntryResponseDto {
  id: string
  product_id: string
  notify_back_in_stock: boolean
  created_at: string
  product: ProductSummaryResponseDto
}

export interface ProductDetailResponseDto {
  id: string
  store_id: string
  store_name: string
  store_slug?: string
  category_id: string
  category_name: string
  category_slug: string
  name: string
  slug: string
  description: string
  status: ProductStatus
  min_price_satang: number
  skus: ProductSkuResponseDto[]
  images?: ProductImageResponseDto[]
  created_at: string
  updated_at: string
  version: number
}

export interface EditProductRequestDto {
  version: number
  name: string
  description: string
  category_id: string
  skus: Array<{ id: string; price_satang: number }>
}

export interface CreateProductRequestDto {
  category_id: string
  name: string
  description: string
  publish_immediately: boolean
  skus: Array<{
    sku_code: string
    price_satang: number
    initial_stock: number
    attributes: Record<string, string>
  }>
}
