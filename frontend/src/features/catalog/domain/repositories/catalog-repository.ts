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
} from '../entities/catalog'

export interface CatalogRepository {
  listCategories(): Promise<readonly Category[]>
  createCategory(input: { name: string; description?: string }): Promise<Category>
  getFacets(categorySlug?: string): Promise<CatalogFacets>
  searchProducts(filter: CatalogSearchFilter): Promise<PagedProducts>
  searchProductsCursor(
    filter: CatalogSearchFilter & { cursor?: string | null; limit?: number },
  ): Promise<CursorPagedProducts>
  getProductBySlug(slug: string): Promise<ProductDetail>
  listSellerProducts(): Promise<readonly ProductDetail[]>
  createSellerProduct(input: CreateProductInput): Promise<ProductDetail>
  editSellerProduct(input: EditProductInput): Promise<ProductDetail>
  updateSellerProductStatus(productId: string, status: ProductStatus): Promise<ProductDetail>
  uploadProductImage(
    productId: string,
    file: File,
    options?: { altText?: string; isPrimary?: boolean },
  ): Promise<ProductImage>
  deleteProductImage(productId: string, imageId: string): Promise<void>
  autocomplete(query: string, limit?: number): Promise<readonly AutocompleteSuggestion[]>
  listWishlist(): Promise<readonly WishlistEntry[]>
  upsertWishlistItem(productId: string, notifyBackInStock?: boolean): Promise<void>
  removeWishlistItem(productId: string): Promise<void>
  listSellerImportJobs(): Promise<readonly ProductImportJob[]>
  importSellerCsv(input: { file?: File; filename?: string; csvText?: string }): Promise<ProductImportJob>
  listActiveFlashSales(): Promise<readonly FlashSaleItem[]>
}
