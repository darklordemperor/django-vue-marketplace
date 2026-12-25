import type {
  CatalogFacets,
  Category,
  PagedProducts,
  ProductDetail,
  ProductImage,
  ProductSku,
  ProductSummary,
} from '../../domain/entities/catalog'
import type {
  CatalogFacetsResponseDto,
  CategoryResponseDto,
  PagedProductSummaryResponseDto,
  ProductDetailResponseDto,
  ProductImageResponseDto,
  ProductSkuResponseDto,
  ProductSummaryResponseDto,
} from '../dto/catalog.dto'

export const CatalogMapper = {
  toCategory(dto: CategoryResponseDto): Category {
    return {
      id: dto.id,
      name: dto.name,
      slug: dto.slug,
      description: dto.description,
      isActive: dto.is_active,
      createdAt: dto.created_at,
    }
  },

  toSku(dto: ProductSkuResponseDto): ProductSku {
    return {
      id: dto.id,
      skuCode: dto.sku_code,
      priceSatang: dto.price_satang,
      attributes: { ...dto.attributes },
      isActive: dto.is_active,
      availableQty: dto.available_qty,
    }
  },

  toImage(dto: ProductImageResponseDto): ProductImage {
    return {
      id: dto.id,
      url: dto.url,
      thumbnailUrl: dto.thumbnail_url,
      altText: dto.alt_text,
      sortOrder: dto.sort_order,
      isPrimary: dto.is_primary,
      contentType: dto.content_type,
      byteSize: dto.byte_size,
    }
  },

  toFacets(dto: CatalogFacetsResponseDto): CatalogFacets {
    return {
      minPriceSatang: dto.min_price_satang,
      maxPriceSatang: dto.max_price_satang,
      attributes: dto.attributes.map((a) => ({
        key: a.key,
        values: [...a.values],
      })),
    }
  },

  toProductSummary(dto: ProductSummaryResponseDto): ProductSummary {
    return {
      id: dto.id,
      storeId: dto.store_id,
      storeName: dto.store_name,
      storeSlug: dto.store_slug ?? '',
      categoryId: dto.category_id,
      categoryName: dto.category_name,
      categorySlug: dto.category_slug,
      name: dto.name,
      slug: dto.slug,
      status: dto.status,
      minPriceSatang: dto.min_price_satang,
      skuCount: dto.sku_count,
      totalAvailableQty: dto.total_available_qty,
      primaryImageUrl: dto.primary_image_url ?? null,
      createdAt: dto.created_at,
    }
  },

  toPagedProducts(dto: PagedProductSummaryResponseDto): PagedProducts {
    return {
      items: dto.items.map(CatalogMapper.toProductSummary),
      totalCount: dto.total_count,
      page: dto.page,
      pageSize: dto.page_size,
      totalPages: dto.total_pages,
    }
  },

  toProductDetail(dto: ProductDetailResponseDto): ProductDetail {
    return {
      id: dto.id,
      storeId: dto.store_id,
      storeName: dto.store_name,
      storeSlug: dto.store_slug ?? '',
      categoryId: dto.category_id,
      categoryName: dto.category_name,
      categorySlug: dto.category_slug,
      name: dto.name,
      slug: dto.slug,
      description: dto.description,
      status: dto.status,
      minPriceSatang: dto.min_price_satang,
      skus: dto.skus.map(CatalogMapper.toSku),
      images: (dto.images ?? []).map(CatalogMapper.toImage),
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
      version: dto.version,
    }
  },
}
