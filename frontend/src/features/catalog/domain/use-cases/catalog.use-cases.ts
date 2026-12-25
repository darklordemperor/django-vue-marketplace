import type {
  CatalogSearchFilter,
  Category,
  CreateProductInput,
  EditProductInput,
  PagedProducts,
  ProductDetail,
  ProductStatus,
} from '../entities/catalog'
import type { CatalogRepository } from '../repositories/catalog-repository'

export class SearchCatalogUseCase {
  private readonly repo: CatalogRepository

  constructor(repo: CatalogRepository) {
    this.repo = repo
  }

  execute(filter: CatalogSearchFilter): Promise<PagedProducts> {
    return this.repo.searchProducts({
      ...filter,
      query: filter.query?.trim() ?? '',
      page: Math.max(1, filter.page ?? 1),
    })
  }
}

export class CreateSellerProductUseCase {
  private readonly repo: CatalogRepository

  constructor(repo: CatalogRepository) {
    this.repo = repo
  }

  execute(input: CreateProductInput): Promise<ProductDetail> {
    return this.repo.createSellerProduct({
      ...input,
      name: input.name.trim(),
      description: input.description.trim(),
      skus: input.skus.map((sku) => ({
        ...sku,
        skuCode: sku.skuCode.trim().toUpperCase(),
      })),
    })
  }
}

export class EditSellerProductUseCase {
  private readonly repo: CatalogRepository

  constructor(repo: CatalogRepository) {
    this.repo = repo
  }

  execute(input: EditProductInput): Promise<ProductDetail> {
    return this.repo.editSellerProduct({
      ...input,
      name: input.name.trim(),
      description: input.description.trim(),
    })
  }
}

export class UpdateSellerProductStatusUseCase {
  private readonly repo: CatalogRepository

  constructor(repo: CatalogRepository) {
    this.repo = repo
  }

  execute(productId: string, status: ProductStatus): Promise<ProductDetail> {
    return this.repo.updateSellerProductStatus(productId, status)
  }
}

export class CreateCategoryUseCase {
  private readonly repo: CatalogRepository

  constructor(repo: CatalogRepository) {
    this.repo = repo
  }

  execute(input: { name: string; description?: string }): Promise<Category> {
    return this.repo.createCategory({
      name: input.name.trim(),
      description: input.description?.trim() ?? '',
    })
  }
}
