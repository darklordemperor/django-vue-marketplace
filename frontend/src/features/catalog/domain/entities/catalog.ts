export type ProductStatus = 'draft' | 'active' | 'archived'
export type CatalogOrdering = 'newest' | 'price_asc' | 'price_desc' | 'name_asc'

export interface Category {
  readonly id: string
  readonly name: string
  readonly slug: string
  readonly description: string
  readonly isActive: boolean
  readonly createdAt: string
}

export interface ProductSku {
  readonly id: string
  readonly skuCode: string
  readonly priceSatang: number
  readonly attributes: Readonly<Record<string, string>>
  readonly isActive: boolean
  readonly availableQty: number
}

export interface ProductImage {
  readonly id: string
  readonly url: string
  /** A smaller copy, or the same address as `url` when there is none. */
  readonly thumbnailUrl: string
  readonly altText: string
  readonly sortOrder: number
  readonly isPrimary: boolean
  readonly contentType: string
  readonly byteSize: number
}

export interface AttributeFacet {
  readonly key: string
  readonly values: readonly string[]
}

export interface CatalogFacets {
  readonly minPriceSatang: number
  readonly maxPriceSatang: number
  readonly attributes: readonly AttributeFacet[]
}

export interface ProductSummary {
  readonly id: string
  readonly storeId: string
  readonly storeName: string
  readonly storeSlug: string
  readonly categoryId: string
  readonly categoryName: string
  readonly categorySlug: string
  readonly name: string
  readonly slug: string
  readonly status: ProductStatus
  readonly minPriceSatang: number
  readonly skuCount: number
  readonly totalAvailableQty: number
  readonly primaryImageUrl: string | null
  readonly createdAt: string
}

export interface ProductDetail {
  readonly id: string
  readonly storeId: string
  readonly storeName: string
  readonly storeSlug: string
  readonly categoryId: string
  readonly categoryName: string
  readonly categorySlug: string
  readonly name: string
  readonly slug: string
  readonly description: string
  readonly status: ProductStatus
  readonly minPriceSatang: number
  readonly skus: readonly ProductSku[]
  readonly images: readonly ProductImage[]
  readonly createdAt: string
  readonly updatedAt: string
  /** Goes up on every edit. Send it back to prove the edit is based on the latest product. */
  readonly version: number
}

export interface PagedProducts {
  readonly items: readonly ProductSummary[]
  readonly totalCount: number
  readonly page: number
  readonly pageSize: number
  readonly totalPages: number
}

export interface CursorPagedProducts {
  readonly items: readonly ProductSummary[]
  readonly nextCursor: string | null
  readonly hasMore: boolean
  readonly pageSize: number
}

export interface AutocompleteSuggestion {
  readonly id: string
  readonly name: string
  readonly slug: string
  readonly categoryName: string
  readonly minPriceSatang: number
}

export interface WishlistEntry {
  readonly id: string
  readonly productId: string
  readonly notifyBackInStock: boolean
  readonly createdAt: string
  readonly product: ProductSummary
}

export interface CatalogSearchFilter {
  readonly query?: string
  readonly categorySlug?: string
  readonly storeSlug?: string
  readonly minPriceSatang?: number
  readonly maxPriceSatang?: number
  readonly attributes?: Readonly<Record<string, string>>
  readonly ordering?: CatalogOrdering
  readonly page?: number
  readonly pageSize?: number
}

export interface CreateSkuVariantInput {
  readonly skuCode: string
  readonly priceSatang: number
  readonly initialStock: number
  readonly attributes: Record<string, string>
}

export interface CreateProductInput {
  readonly categoryId: string
  readonly name: string
  readonly description: string
  readonly publishImmediately: boolean
  readonly skus: readonly CreateSkuVariantInput[]
}

export interface EditProductInput {
  readonly productId: string
  readonly version: number
  readonly name: string
  readonly description: string
  readonly categoryId: string
  readonly skus: readonly { readonly id: string; readonly priceSatang: number }[]
}

export interface CsvRowError {
  readonly rowNumber: number
  readonly skuCode: string
  readonly error: string
}

export interface ProductImportJob {
  readonly id: string
  readonly filename: string
  readonly status: string
  readonly totalRows: number
  readonly importedCount: number
  readonly failedCount: number
  readonly rowErrors: readonly CsvRowError[]
  readonly createdAt: string
}

export interface FlashSaleItem {
  readonly id: string
  readonly campaignId: string
  readonly campaignName: string
  readonly productId: string
  readonly productName: string
  readonly productSlug: string
  readonly skuId: string
  readonly skuCode: string
  readonly originalPriceSatang: number
  readonly salePriceSatang: number
  readonly discountPercent: number
  readonly quotaLimit: number
  readonly soldCount: number
  readonly remainingQuota: number
  readonly perUserLimit: number
  readonly startsAt: string
  readonly endsAt: string
}
