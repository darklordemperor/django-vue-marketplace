import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type {
  AutocompleteSuggestion,
  CatalogFacets,
  CatalogSearchFilter,
  Category,
  CreateProductInput,
  CursorPagedProducts,
  PagedProducts,
  ProductDetail,
  ProductImage,
  ProductStatus,
  ProductSummary,
  WishlistEntry,
} from '../../domain/entities/catalog'
import type { CatalogRepository } from '../../domain/repositories/catalog-repository'
import ProductCard from '../components/ProductCard.vue'
import ProductListPage from './ProductListPage.vue'

function makeProduct(id: string, name: string): ProductSummary {
  return {
    id,
    storeId: 'store-1',
    storeName: 'Rama IX Tech Depot',
    storeSlug: 'rama-ix-tech-depot',
    categoryId: 'cat-1',
    categoryName: 'Mechanical Keyboards',
    categorySlug: 'mechanical-keyboards',
    name,
    slug: name.toLowerCase().replace(/\s+/g, '-'),
    status: 'active',
    minPriceSatang: 459000,
    skuCount: 2,
    totalAvailableQty: 24,
    primaryImageUrl: null,
    createdAt: '2026-12-23T05:00:00Z',
  }
}

function makePage(items: readonly ProductSummary[]): PagedProducts {
  return {
    items,
    totalCount: items.length,
    page: 1,
    pageSize: 12,
    totalPages: 1,
  }
}

interface Deferred<T> {
  promise: Promise<T>
  resolve: (val: T) => void
}

function createDeferred<T>(): Deferred<T> {
  let resolve!: (val: T) => void
  const promise = new Promise<T>((res) => {
    resolve = res
  })
  return { promise, resolve }
}

class ControlledCatalogRepository implements CatalogRepository {
  public pendingSearches: Array<{ filter: CatalogSearchFilter; deferred: Deferred<PagedProducts> }> =
    []

  async listCategories(): Promise<readonly Category[]> {
    return [
      {
        id: 'cat-1',
        name: 'Mechanical Keyboards',
        slug: 'mechanical-keyboards',
        description: 'Custom keyboards',
        isActive: true,
        createdAt: '2026-12-23T05:00:00Z',
      },
    ]
  }

  async getFacets(): Promise<CatalogFacets> {
    return {
      minPriceSatang: 100000,
      maxPriceSatang: 900000,
      attributes: [{ key: 'switch', values: ['Linear', 'Tactile'] }],
    }
  }

  async uploadProductImage(): Promise<ProductImage> {
    throw new Error('Not used in test')
  }

  async deleteProductImage(): Promise<void> {}

  async autocomplete(): Promise<readonly AutocompleteSuggestion[]> {
    return []
  }

  async listWishlist(): Promise<readonly WishlistEntry[]> {
    return []
  }

  async upsertWishlistItem(): Promise<void> {}

  async removeWishlistItem(): Promise<void> {}

  async searchProducts(filter: CatalogSearchFilter): Promise<PagedProducts> {
    const deferred = createDeferred<PagedProducts>()
    this.pendingSearches.push({ filter, deferred })
    return deferred.promise
  }

  async searchProductsCursor(): Promise<CursorPagedProducts> {
    return { items: [], nextCursor: null, hasMore: false, pageSize: 12 }
  }

  async createCategory(): Promise<Category> {
    throw new Error('Not used in test')
  }

  async getProductBySlug(): Promise<ProductDetail> {
    throw new Error('Not used in test')
  }

  async listSellerProducts(): Promise<readonly ProductDetail[]> {
    return []
  }

  async createSellerProduct(_input: CreateProductInput): Promise<ProductDetail> {
    void _input
    throw new Error('Not used in test')
  }

  async editSellerProduct(): Promise<ProductDetail> {
    throw new Error('Not used in test')
  }

  async updateSellerProductStatus(
    _productId: string,
    _status: ProductStatus,
  ): Promise<ProductDetail> {
    void _productId
    void _status
    throw new Error('Not used in test')
  }

  async listSellerImportJobs() {
    return []
  }

  async importSellerCsv(): Promise<never> {
    throw new Error('Not used in test')
  }

  async listActiveFlashSales() {
    return []
  }
}

describe('ProductListPage (Keep-Previous-Data Real-Time Search & Stale Request Guard)', () => {
  let repo: ControlledCatalogRepository

  beforeEach(() => {
    vi.useFakeTimers()
    setActivePinia(createPinia())
    repo = new ControlledCatalogRepository()
    setContainerForTests(createAppDependencies({ catalogRepository: repo }))
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  async function mountPage() {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/', component: ProductListPage },
        { path: '/products/:slug', component: { template: '<div />' } },
        { path: '/stores/:slug', component: { template: '<div />' } },
        { path: '/seller/apply', component: { template: '<div />' } },
      ],
    })
    await router.push('/')
    await router.isReady()

    const wrapper = mount(ProductListPage, {
      global: {
        plugins: [router],
      },
    })
    await flushPromises()
    return wrapper
  }

  it('shows the skeleton, not "no products", while the categories are still on their way', async () => {
    vi.spyOn(repo, 'listCategories').mockReturnValue(new Promise(() => {}))
    const wrapper = await mountPage()

    expect(repo.pendingSearches).toHaveLength(0)
    expect(wrapper.get('[role="status"]').text()).toBe('Loading marketplace catalog...')
    expect(wrapper.text()).not.toContain('No active products match your filter')
  })

  it('keeps existing ProductCard grid mounted while debounced search refetch is in flight', async () => {
    const wrapper = await mountPage()

    // Initial load has no previous data, so initial loading state is visible
    expect(repo.pendingSearches).toHaveLength(1)
    expect(wrapper.text()).toContain('Loading marketplace catalog...')

    // Resolve initial catalog load with 2 products
    repo.pendingSearches[0]!.deferred.resolve(
      makePage([makeProduct('p-1', 'Carbon Wireless Mouse'), makeProduct('p-2', 'Precision 75 Keyboard')]),
    )
    await flushPromises()

    expect(wrapper.findAllComponents(ProductCard)).toHaveLength(2)

    // User types into real-time search box and pauses 300ms
    const searchBox = wrapper.get('input[type="search"]')
    await searchBox.setValue('Keyboard')
    vi.advanceTimersByTime(300)
    await flushPromises()

    // Second search request is now in flight (unresolved)
    expect(repo.pendingSearches).toHaveLength(2)
    expect(repo.pendingSearches[1]!.filter.query).toBe('Keyboard')

    // CRITICAL UX ASSERTION: Existing 2 ProductCard items MUST remain mounted (no full-grid teardown!)
    expect(wrapper.findAllComponents(ProductCard)).toHaveLength(2)
    expect(wrapper.text()).not.toContain('Loading marketplace catalog...')

    // Resolve in-flight search with filtered 1 product
    repo.pendingSearches[1]!.deferred.resolve(
      makePage([makeProduct('p-2', 'Precision 75 Keyboard')]),
    )
    await flushPromises()

    expect(wrapper.findAllComponents(ProductCard)).toHaveLength(1)
    expect(wrapper.text()).toContain('Precision 75 Keyboard')
    expect(wrapper.text()).not.toContain('Carbon Wireless Mouse')
  })

  it('ignores out-of-order stale search responses when user types another query quickly', async () => {
    const wrapper = await mountPage()

    // Resolve initial load
    repo.pendingSearches[0]!.deferred.resolve(
      makePage([makeProduct('p-1', 'Carbon Wireless Mouse')]),
    )
    await flushPromises()

    const searchBox = wrapper.get('input[type="search"]')

    // Request #1: "Key"
    await searchBox.setValue('Key')
    vi.advanceTimersByTime(300)
    await flushPromises()
    expect(repo.pendingSearches).toHaveLength(2)

    // Request #2: "OLED" fired before Request #1 finishes
    await searchBox.setValue('OLED')
    vi.advanceTimersByTime(300)
    await flushPromises()
    expect(repo.pendingSearches).toHaveLength(3)

    // Request #2 ("OLED") finishes FIRST
    repo.pendingSearches[2]!.deferred.resolve(
      makePage([makeProduct('p-9', 'Reference 27 OLED Monitor')]),
    )
    await flushPromises()
    expect(wrapper.text()).toContain('Reference 27 OLED Monitor')

    // Stale Request #1 ("Key") finishes AFTER Request #2 — must be discarded!
    repo.pendingSearches[1]!.deferred.resolve(
      makePage([makeProduct('p-2', 'Precision 75 Keyboard')]),
    )
    await flushPromises()

    expect(wrapper.text()).toContain('Reference 27 OLED Monitor')
    expect(wrapper.text()).not.toContain('Precision 75 Keyboard')
  })

  it('shows a custom themed Clear search (x) button when searchInput is non-empty and clears immediately on click', async () => {
    const wrapper = await mountPage()

    repo.pendingSearches[0]!.deferred.resolve(
      makePage([makeProduct('p-1', 'Carbon 49g Wireless Mouse')]),
    )
    await flushPromises()

    // Hidden when empty
    expect(wrapper.find('button[aria-label="Clear search"]').exists()).toBe(false)

    const searchBox = wrapper.get('input[type="search"]')
    await searchBox.setValue('carbon')

    // Visible immediately as soon as user types
    const clearBtn = wrapper.find('button[aria-label="Clear search"]')
    expect(clearBtn.exists()).toBe(true)

    vi.advanceTimersByTime(300)
    await flushPromises()
    repo.pendingSearches[1]!.deferred.resolve(
      makePage([makeProduct('p-1', 'Carbon 49g Wireless Mouse')]),
    )
    await flushPromises()

    // Clicking Clear resets input value immediately without waiting 300ms debounce
    await clearBtn.trigger('click')
    await flushPromises()

    expect((searchBox.element as HTMLInputElement).value).toBe('')
    expect(wrapper.find('button[aria-label="Clear search"]').exists()).toBe(false)
    expect(repo.pendingSearches).toHaveLength(3)
    expect(repo.pendingSearches[2]!.filter.query).toBe('')

    // Advancing 300ms must NOT fire a duplicate fetch
    vi.advanceTimersByTime(300)
    await flushPromises()
    expect(repo.pendingSearches).toHaveLength(3)
  })
})
