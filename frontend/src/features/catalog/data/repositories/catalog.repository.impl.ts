import { makeThumbnail } from '@/core/images/make-thumbnail'
import type {
  AutocompleteSuggestion,
  CatalogFacets,
  CatalogSearchFilter,
  Category,
  CreateProductInput,
  CursorPagedProducts,
  EditProductInput,
  FlashSaleItem,
  PagedProducts,
  ProductDetail,
  ProductImage,
  ProductImportJob,
  ProductStatus,
  WishlistEntry,
} from '../../domain/entities/catalog'
import type { CatalogRepository } from '../../domain/repositories/catalog-repository'
import type { CatalogApiDataSource } from '../datasources/catalog-api.datasource'
import { CatalogMapper } from '../mappers/catalog.mapper'

export class CatalogRepositoryImpl implements CatalogRepository {
  private readonly api: CatalogApiDataSource

  constructor(api: CatalogApiDataSource) {
    this.api = api
  }

  async listCategories(): Promise<readonly Category[]> {
    const dtos = await this.api.listCategories()
    return dtos.map(CatalogMapper.toCategory)
  }

  async createCategory(input: { name: string; description?: string }): Promise<Category> {
    const dto = await this.api.createCategory(input)
    return CatalogMapper.toCategory(dto)
  }

  async getFacets(categorySlug?: string): Promise<CatalogFacets> {
    const dto = await this.api.getFacets(categorySlug)
    return CatalogMapper.toFacets(dto)
  }

  async searchProducts(filter: CatalogSearchFilter): Promise<PagedProducts> {
    const dto = await this.api.searchProducts(filter)
    return CatalogMapper.toPagedProducts(dto)
  }

  async searchProductsCursor(
    filter: CatalogSearchFilter & { cursor?: string | null; limit?: number },
  ): Promise<CursorPagedProducts> {
    const dto = await this.api.searchProductsCursor(filter)
    return {
      items: dto.items.map(CatalogMapper.toProductSummary),
      nextCursor: dto.next_cursor,
      hasMore: dto.has_more,
      pageSize: dto.page_size,
    }
  }

  async getProductBySlug(slug: string): Promise<ProductDetail> {
    const dto = await this.api.getProductBySlug(slug)
    return CatalogMapper.toProductDetail(dto)
  }

  async listSellerProducts(): Promise<readonly ProductDetail[]> {
    const dtos = await this.api.listSellerProducts()
    return dtos.map(CatalogMapper.toProductDetail)
  }

  async createSellerProduct(input: CreateProductInput): Promise<ProductDetail> {
    const dto = await this.api.createSellerProduct({
      category_id: input.categoryId,
      name: input.name,
      description: input.description,
      publish_immediately: input.publishImmediately,
      skus: input.skus.map((s) => ({
        sku_code: s.skuCode,
        price_satang: s.priceSatang,
        initial_stock: s.initialStock,
        attributes: s.attributes,
      })),
    })
    return CatalogMapper.toProductDetail(dto)
  }

  async editSellerProduct(input: EditProductInput): Promise<ProductDetail> {
    const dto = await this.api.editSellerProduct(input.productId, {
      version: input.version,
      name: input.name,
      description: input.description,
      category_id: input.categoryId,
      skus: input.skus.map((s) => ({ id: s.id, price_satang: s.priceSatang })),
    })
    return CatalogMapper.toProductDetail(dto)
  }

  async updateSellerProductStatus(
    productId: string,
    status: ProductStatus,
  ): Promise<ProductDetail> {
    const dto = await this.api.updateSellerProductStatus(productId, status)
    return CatalogMapper.toProductDetail(dto)
  }

  async uploadProductImage(
    productId: string,
    file: File,
    options?: { altText?: string; isPrimary?: boolean },
  ): Promise<ProductImage> {
    const dto = await this.api.uploadProductImage(
      productId,
      file,
      await makeThumbnail(file),
      options,
    )
    return CatalogMapper.toImage(dto)
  }

  async deleteProductImage(productId: string, imageId: string): Promise<void> {
    await this.api.deleteProductImage(productId, imageId)
  }

  async autocomplete(query: string, limit = 6): Promise<readonly AutocompleteSuggestion[]> {
    const dtos = await this.api.autocomplete(query, limit)
    return dtos.map((d) => ({
      id: d.id,
      name: d.name,
      slug: d.slug,
      categoryName: d.category_name,
      minPriceSatang: d.min_price_satang,
    }))
  }

  async listWishlist(): Promise<readonly WishlistEntry[]> {
    const dtos = await this.api.listWishlist()
    return dtos.map((d) => ({
      id: d.id,
      productId: d.product_id,
      notifyBackInStock: d.notify_back_in_stock,
      createdAt: d.created_at,
      product: CatalogMapper.toProductSummary(d.product),
    }))
  }

  async upsertWishlistItem(productId: string, notifyBackInStock = false): Promise<void> {
    await this.api.upsertWishlistItem(productId, notifyBackInStock)
  }

  async removeWishlistItem(productId: string): Promise<void> {
    await this.api.removeWishlistItem(productId)
  }

  async listSellerImportJobs(): Promise<readonly ProductImportJob[]> {
    const dtos = await this.api.listSellerImportJobs()
    return dtos.map((d) => ({
      id: d.id,
      filename: d.filename,
      status: d.status,
      totalRows: d.total_rows,
      importedCount: d.imported_count,
      failedCount: d.failed_count,
      rowErrors: d.row_errors.map((e) => ({
        rowNumber: e.row_number,
        skuCode: e.sku_code,
        error: e.error,
      })),
      createdAt: d.created_at,
    }))
  }

  async importSellerCsv(input: {
    file?: File
    filename?: string
    csvText?: string
  }): Promise<ProductImportJob> {
    const d = await this.api.importSellerCsv(input)
    return {
      id: d.id,
      filename: d.filename,
      status: d.status,
      totalRows: d.total_rows,
      importedCount: d.imported_count,
      failedCount: d.failed_count,
      rowErrors: d.row_errors.map((e) => ({
        rowNumber: e.row_number,
        skuCode: e.sku_code,
        error: e.error,
      })),
      createdAt: d.created_at,
    }
  }

  async listActiveFlashSales(): Promise<readonly FlashSaleItem[]> {
    const dtos = await this.api.listActiveFlashSales()
    return dtos.map((d) => ({
      id: d.id,
      campaignId: d.campaign_id,
      campaignName: d.campaign_name,
      productId: d.product_id,
      productName: d.product_name,
      productSlug: d.product_slug,
      skuId: d.sku_id,
      skuCode: d.sku_code,
      originalPriceSatang: d.original_price_satang,
      salePriceSatang: d.sale_price_satang,
      discountPercent: d.discount_percent,
      quotaLimit: d.quota_limit,
      soldCount: d.sold_count,
      remainingQuota: d.remaining_quota,
      perUserLimit: d.per_user_limit,
      startsAt: d.starts_at,
      endsAt: d.ends_at,
    }))
  }
}
