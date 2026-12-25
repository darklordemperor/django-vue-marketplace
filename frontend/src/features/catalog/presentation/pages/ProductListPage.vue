<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSelect, { type SelectOption } from '@/core/design-system/BaseSelect.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type {
  AutocompleteSuggestion,
  CatalogFacets,
  CatalogOrdering,
  Category,
  FlashSaleItem,
  PagedProducts,
  ProductSummary,
} from '../../domain/entities/catalog'
import FlashSaleStrip from '../components/FlashSaleStrip.vue'
import ProductCard from '../components/ProductCard.vue'
import ProductGridSkeleton from '../components/ProductGridSkeleton.vue'
import { useDebouncedRef } from '../composables/useDebounce'
import { useIntersectionObserver } from '../composables/useIntersectionObserver'

const orderingOptions = computed<readonly SelectOption[]>(() => [
  { value: 'newest', label: t('Newest arrivals') },
  { value: 'price_asc', label: t('Price: Low to High') },
  { value: 'price_desc', label: t('Price: High to Low') },
  { value: 'name_asc', label: t('Name: A – Z') },
])

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const categories = ref<readonly Category[]>([])
const flashSales = ref<readonly FlashSaleItem[]>([])
const facets = ref<CatalogFacets | null>(null)
const paged = ref<PagedProducts | null>(null)
const paginationMode = ref<'offset' | 'cursor'>('offset')
const cursorItems = ref<readonly ProductSummary[]>([])
const nextCursor = ref<string | null>(null)
const hasMoreCursor = ref(false)
const isLoadingMoreCursor = ref(false)
const infiniteSentinelRef = ref<HTMLElement | null>(null)
const isLoading = ref(true)
const errorMessage = ref<string | null>(null)
let latestRequestId = 0

const displayedItems = computed<readonly ProductSummary[]>(() =>
  paginationMode.value === 'cursor' ? cursorItems.value : (paged.value?.items ?? []),
)

const isInitialLoading = computed(() =>
  paginationMode.value === 'cursor'
    ? isLoading.value && cursorItems.value.length === 0
    : isLoading.value && paged.value === null,
)
const isRefreshing = computed(() =>
  paginationMode.value === 'cursor'
    ? isLoading.value && cursorItems.value.length > 0
    : isLoading.value && paged.value !== null,
)

const searchInputRef = ref<HTMLInputElement | null>(null)
const searchInput = ref(typeof route.query.q === 'string' ? route.query.q : '')
const debouncedSearch = useDebouncedRef(searchInput, 300)
const autocompleteItems = ref<readonly AutocompleteSuggestion[]>([])
const showAutocomplete = ref(false)
const activeSuggestionIdx = ref(-1)
const selectedCategory = ref(typeof route.query.category === 'string' ? route.query.category : '')
const selectedOrdering = ref<string>(
  typeof route.query.ordering === 'string' ? route.query.ordering : 'newest',
)
const minPriceThb = ref(typeof route.query.min_price === 'string' ? route.query.min_price : '')
const maxPriceThb = ref(typeof route.query.max_price === 'string' ? route.query.max_price : '')
const debouncedMinPrice = useDebouncedRef(minPriceThb, 300)
const debouncedMaxPrice = useDebouncedRef(maxPriceThb, 300)

function readInitialAttributes(): Record<string, string> {
  const out: Record<string, string> = {}
  for (const [k, v] of Object.entries(route.query)) {
    if (k.startsWith('attr_') && typeof v === 'string' && v.trim()) {
      out[k.slice(5)] = v.trim()
    }
  }
  return out
}

const selectedAttributes = ref<Record<string, string>>(readInitialAttributes())
const showAdvancedFilters = ref(
  Boolean(minPriceThb.value || maxPriceThb.value || Object.keys(selectedAttributes.value).length),
)
const currentPage = ref(Number(route.query.page) > 0 ? Number(route.query.page) : 1)

const categoryOptions = computed<readonly SelectOption[]>(() => [
  { value: '', label: t('All Categories') },
  ...categories.value.map((cat) => ({ value: cat.slug, label: cat.name })),
])

const visibleFacets = computed(() => (facets.value?.attributes ?? []).slice(0, 4))

const activeFilterChips = computed(() => {
  const chips: Array<{ id: string; label: string; remove: () => void }> = []
  if (minPriceThb.value.trim()) {
    chips.push({
      id: 'min_price',
      label: t('Min ฿{price}', { price: minPriceThb.value.trim() }),
      remove: () => {
        minPriceThb.value = ''
        debouncedMinPrice.value = ''
      },
    })
  }
  if (maxPriceThb.value.trim()) {
    chips.push({
      id: 'max_price',
      label: t('Max ฿{price}', { price: maxPriceThb.value.trim() }),
      remove: () => {
        maxPriceThb.value = ''
        debouncedMaxPrice.value = ''
      },
    })
  }
  for (const [key, value] of Object.entries(selectedAttributes.value)) {
    if (value) {
      chips.push({
        id: `attr_${key}`,
        label: `${key}: ${value}`,
        remove: () => setAttributeFilter(key, ''),
      })
    }
  }
  return chips
})

function parseThbStringToSatang(raw: string): number | undefined {
  const cleaned = raw.trim()
  if (!cleaned) return undefined
  const num = Number(cleaned)
  if (!Number.isFinite(num) || num <= 0) return undefined
  return Math.round(num * 100)
}

function setAttributeFilter(key: string, value: string): void {
  const next = { ...selectedAttributes.value }
  if (!value.trim()) {
    delete next[key]
  } else {
    next[key] = value.trim()
  }
  selectedAttributes.value = next
}

function clearAllAdvancedFilters(): void {
  minPriceThb.value = ''
  maxPriceThb.value = ''
  debouncedMinPrice.value = ''
  debouncedMaxPrice.value = ''
  selectedAttributes.value = {}
}

async function loadFacets(): Promise<void> {
  try {
    const { catalogRepository } = getContainer()
    facets.value = await catalogRepository.getFacets(selectedCategory.value || undefined)
  } catch {
    facets.value = null
  }
}

async function loadCatalog(): Promise<void> {
  const requestId = ++latestRequestId
  isLoading.value = true
  errorMessage.value = null
  try {
    if (paginationMode.value === 'cursor') {
      const { catalogRepository } = getContainer()
      const res = await catalogRepository.searchProductsCursor({
        query: debouncedSearch.value,
        categorySlug: selectedCategory.value,
        minPriceSatang: parseThbStringToSatang(debouncedMinPrice.value),
        maxPriceSatang: parseThbStringToSatang(debouncedMaxPrice.value),
        attributes: selectedAttributes.value,
        limit: 12,
      })
      if (requestId !== latestRequestId) return
      cursorItems.value = res.items
      nextCursor.value = res.nextCursor
      hasMoreCursor.value = res.hasMore
    } else {
      const { searchCatalogUseCase } = getContainer()
      const result = await searchCatalogUseCase.execute({
        query: debouncedSearch.value,
        categorySlug: selectedCategory.value,
        minPriceSatang: parseThbStringToSatang(debouncedMinPrice.value),
        maxPriceSatang: parseThbStringToSatang(debouncedMaxPrice.value),
        attributes: selectedAttributes.value,
        ordering: (selectedOrdering.value as CatalogOrdering) || 'newest',
        page: currentPage.value,
        pageSize: 12,
      })
      if (requestId !== latestRequestId) return
      paged.value = result
    }
  } catch (err) {
    if (requestId !== latestRequestId) return
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to load marketplace items.')
  } finally {
    if (requestId === latestRequestId) {
      isLoading.value = false
    }
  }
}

async function loadMoreCursor(): Promise<void> {
  if (
    paginationMode.value !== 'cursor' ||
    !hasMoreCursor.value ||
    !nextCursor.value ||
    isLoadingMoreCursor.value ||
    isLoading.value
  ) {
    return
  }
  isLoadingMoreCursor.value = true
  try {
    const { catalogRepository } = getContainer()
    const res = await catalogRepository.searchProductsCursor({
      cursor: nextCursor.value,
      query: debouncedSearch.value,
      categorySlug: selectedCategory.value,
      minPriceSatang: parseThbStringToSatang(debouncedMinPrice.value),
      maxPriceSatang: parseThbStringToSatang(debouncedMaxPrice.value),
      attributes: selectedAttributes.value,
      limit: 12,
    })
    cursorItems.value = [...cursorItems.value, ...res.items]
    nextCursor.value = res.nextCursor
    hasMoreCursor.value = res.hasMore
  } finally {
    isLoadingMoreCursor.value = false
  }
}

useIntersectionObserver(infiniteSentinelRef, () => {
  void loadMoreCursor()
})

function syncQueryAndReload(resetPage = true): void {
  if (resetPage) {
    currentPage.value = 1
  }
  const attrQuery: Record<string, string> = {}
  for (const [k, v] of Object.entries(selectedAttributes.value)) {
    if (v) attrQuery[`attr_${k}`] = v
  }
  void router.replace({
    query: {
      ...(debouncedSearch.value ? { q: debouncedSearch.value } : {}),
      ...(selectedCategory.value ? { category: selectedCategory.value } : {}),
      ...(debouncedMinPrice.value.trim() ? { min_price: debouncedMinPrice.value.trim() } : {}),
      ...(debouncedMaxPrice.value.trim() ? { max_price: debouncedMaxPrice.value.trim() } : {}),
      ...attrQuery,
      ...(selectedOrdering.value !== 'newest' ? { ordering: selectedOrdering.value } : {}),
      ...(currentPage.value > 1 ? { page: String(currentPage.value) } : {}),
    },
  })
  void loadCatalog()
}

watch(
  [
    debouncedSearch,
    selectedCategory,
    selectedOrdering,
    debouncedMinPrice,
    debouncedMaxPrice,
    selectedAttributes,
    paginationMode,
  ],
  () => {
    syncQueryAndReload(true)
  },
)

watch(selectedCategory, () => {
  void loadFacets()
})

function goToPage(targetPage: number): void {
  currentPage.value = targetPage
  syncQueryAndReload(false)
}

watch(debouncedSearch, async (term) => {
  const cleaned = term.trim()
  if (cleaned.length < 2) {
    autocompleteItems.value = []
    activeSuggestionIdx.value = -1
    return
  }
  try {
    const { catalogRepository } = getContainer()
    autocompleteItems.value = await catalogRepository.autocomplete(cleaned, 6)
    activeSuggestionIdx.value = -1
  } catch {
    autocompleteItems.value = []
  }
})

function onSearchKeydown(event: KeyboardEvent): void {
  if (!showAutocomplete.value || autocompleteItems.value.length === 0) return
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    activeSuggestionIdx.value =
      (activeSuggestionIdx.value + 1) % autocompleteItems.value.length
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    activeSuggestionIdx.value =
      (activeSuggestionIdx.value - 1 + autocompleteItems.value.length) %
      autocompleteItems.value.length
  } else if (event.key === 'Enter' && activeSuggestionIdx.value >= 0) {
    event.preventDefault()
    const picked = autocompleteItems.value[activeSuggestionIdx.value]
    if (picked) {
      showAutocomplete.value = false
      void router.push(`/products/${picked.slug}`)
    }
  } else if (event.key === 'Escape') {
    showAutocomplete.value = false
  }
}

function hideAutocompleteDelayed(): void {
  setTimeout(() => {
    showAutocomplete.value = false
  }, 150)
}

function clearSearch(): void {
  searchInput.value = ''
  debouncedSearch.value = ''
  autocompleteItems.value = []
  showAutocomplete.value = false
  searchInputRef.value?.focus()
}

onMounted(async () => {
  const { catalogRepository } = getContainer()
  const [cats, deals] = await Promise.all([
    catalogRepository.listCategories().catch(() => []),
    catalogRepository.listActiveFlashSales().catch(() => []),
  ])
  categories.value = cats
  flashSales.value = deals
  await Promise.all([loadCatalog(), loadFacets()])
})
</script>

<template>
  <div class="flex min-w-0 flex-col gap-6">
    <FlashSaleStrip v-if="flashSales.length > 0" :items="flashSales" />

    <BaseCard>
      <div class="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2">
            <BaseBadge variant="brand">{{ t('Multi-Vendor Catalog') }}</BaseBadge>
            <BaseBadge variant="success">{{ t('PostgreSQL 18 JSONB + GIN') }}</BaseBadge>
          </div>
          <h1 class="mt-2 text-xl font-bold text-ink-primary sm:text-2xl">
            {{ t('Discover Verified Stores') }}
          </h1>
          <p class="mt-1 text-sm text-ink-secondary">
            {{ t('Filter products by category, search terms, price bounds, and live JSONB SKU specs.') }}
          </p>
        </div>

        <RouterLink v-if="authStore.userRole === 'customer'" to="/seller/apply" class="shrink-0">
          <BaseButton variant="secondary">{{ t('Become a Seller') }}</BaseButton>
        </RouterLink>
      </div>

      <div
        class="mt-6 grid grid-cols-1 gap-3 border-t border-line-subtle pt-5 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div class="relative min-w-0 sm:col-span-2">
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
            aria-hidden="true"
            class="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-ink-muted"
          >
            <path
              fill-rule="evenodd"
              d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.452 4.391l3.328 3.329a.75.75 0 1 1-1.06 1.06l-3.329-3.328A7 7 0 0 1 2 9Z"
              clip-rule="evenodd"
            />
          </svg>

          <input
            ref="searchInputRef"
            v-model="searchInput"
            type="search"
            :aria-label="t('Search products')"
            :placeholder="t('Search products or descriptions (typo-tolerant)...')"
            :class="[
              'w-full min-w-0 rounded-control border border-line-strong bg-surface-card py-2.5 pl-9 text-sm text-ink-primary transition placeholder:text-ink-muted focus:border-brand-600 focus:outline-2 focus:outline-brand-600',
              isRefreshing && searchInput ? 'pr-30' : isRefreshing ? 'pr-24' : searchInput ? 'pr-10' : 'pr-3.5',
            ]"
            @focus="showAutocomplete = true"
            @blur="hideAutocompleteDelayed"
            @keydown="onSearchKeydown"
          />

          <ul
            v-if="showAutocomplete && autocompleteItems.length > 0"
            role="listbox"
            :aria-label="t('Search suggestions')"
            class="absolute top-full right-0 left-0 z-40 mt-1.5 overflow-hidden rounded-card border border-line-strong bg-surface-card p-1 shadow-card"
          >
            <li
              v-for="(sug, idx) in autocompleteItems"
              :key="sug.id"
              role="option"
              :aria-selected="idx === activeSuggestionIdx"
            >
              <RouterLink
                :to="`/products/${sug.slug}`"
                :class="[
                  'flex items-center justify-between gap-2 rounded-control px-3 py-2 text-xs transition',
                  idx === activeSuggestionIdx
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-ink-primary hover:bg-surface-muted',
                ]"
                @mousedown.prevent="router.push(`/products/${sug.slug}`)"
              >
                <div class="min-w-0">
                  <div class="truncate font-semibold">{{ sug.name }}</div>
                  <div class="text-[11px] text-ink-muted">{{ sug.categoryName }}</div>
                </div>
                <span class="shrink-0 font-mono font-bold tabular-nums text-brand-700">
                  {{ formatSatangToThb(sug.minPriceSatang) }}
                </span>
              </RouterLink>
            </li>
          </ul>

          <div class="absolute inset-y-0 right-2.5 flex items-center gap-1.5">
            <span
              v-if="isRefreshing"
              aria-live="polite"
              class="pointer-events-none rounded-pill bg-surface-muted px-2 py-0.5 text-xs font-medium text-ink-secondary"
            >
              {{ t('Updating…') }}
            </span>

            <button
              v-if="searchInput.length > 0"
              type="button"
              :aria-label="t('Clear search')"
              :title="t('Clear search')"
              class="flex size-6 shrink-0 items-center justify-center rounded-control text-ink-muted transition hover:bg-surface-muted hover:text-ink-primary focus:outline-2 focus:outline-brand-600"
              @click="clearSearch"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                aria-hidden="true"
                class="size-4"
              >
                <path
                  d="M6.28 5.22a.75.75 0 0 0-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 1 0 1.06 1.06L10 11.06l3.72 3.72a.75.75 0 1 0 1.06-1.06L11.06 10l3.72-3.72a.75.75 0 0 0-1.06-1.06L10 8.94 6.28 5.22Z"
                />
              </svg>
            </button>
          </div>
        </div>

        <BaseSelect
          id="catalog-category-filter"
          v-model="selectedCategory"
          :aria-label="t('Filter by category')"
          :options="categoryOptions"
        />

        <BaseSelect
          id="catalog-ordering-filter"
          v-model="selectedOrdering"
          :aria-label="t('Sort products')"
          :options="orderingOptions"
        />
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-3">
          <button
            type="button"
            class="text-xs font-semibold text-brand-600 transition hover:text-brand-700"
            @click="showAdvancedFilters = !showAdvancedFilters"
          >
            {{ showAdvancedFilters ? t('Hide Price & JSONB Spec Filters') : t('Show Price & JSONB Spec Filters') }}
          </button>

          <div
            class="inline-flex items-center rounded-control border border-line-subtle bg-surface-muted p-0.5 text-[11px] font-semibold"
          >
            <button
              type="button"
              :class="[
                'rounded-control px-2 py-0.5 transition',
                paginationMode === 'offset'
                  ? 'bg-surface-card text-ink-primary shadow-xs'
                  : 'text-ink-muted hover:text-ink-primary',
              ]"
              @click="paginationMode = 'offset'"
            >
              {{ t('Pages') }}
            </button>
            <button
              type="button"
              :class="[
                'rounded-control px-2 py-0.5 transition',
                paginationMode === 'cursor'
                  ? 'bg-surface-card text-ink-primary shadow-xs'
                  : 'text-ink-muted hover:text-ink-primary',
              ]"
              @click="paginationMode = 'cursor'"
            >
              {{ t('UUIDv7 Infinite Scroll') }}
            </button>
          </div>
        </div>

        <div v-if="activeFilterChips.length > 0" class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="chip in activeFilterChips"
            :key="chip.id"
            type="button"
            class="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
            @click="chip.remove()"
          >
            <span>{{ chip.label }}</span>
            <span aria-hidden="true">&times;</span>
          </button>
          <button
            type="button"
            class="text-xs font-medium text-ink-muted underline hover:text-ink-primary"
            @click="clearAllAdvancedFilters"
          >
            {{ t('Reset filters') }}
          </button>
        </div>
      </div>

      <div
        v-if="showAdvancedFilters"
        class="mt-3 grid grid-cols-1 gap-3 rounded-control border border-line-subtle bg-surface-muted p-4 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div class="flex flex-col gap-1">
          <label for="filter-min-price" class="text-xs font-semibold text-ink-secondary">
            {{ t('Min Price (THB)') }}
          </label>
          <input
            id="filter-min-price"
            v-model="minPriceThb"
            type="number"
            min="0"
            :placeholder="t('e.g. {example}', { example: 1000 })"
            class="rounded-control border border-line-strong bg-surface-card px-3 py-2 text-sm text-ink-primary"
          />
        </div>

        <div class="flex flex-col gap-1">
          <label for="filter-max-price" class="text-xs font-semibold text-ink-secondary">
            {{ t('Max Price (THB)') }}
          </label>
          <input
            id="filter-max-price"
            v-model="maxPriceThb"
            type="number"
            min="0"
            :placeholder="t('e.g. {example}', { example: 20000 })"
            class="rounded-control border border-line-strong bg-surface-card px-3 py-2 text-sm text-ink-primary"
          />
        </div>

        <BaseSelect
          v-for="facet in visibleFacets"
          :id="`facet-${facet.key}`"
          :key="facet.key"
          :model-value="selectedAttributes[facet.key] ?? ''"
          :label="t('Spec: {name}', { name: facet.key })"
          :options="[
            { value: '', label: t('Any {name}', { name: facet.key }) },
            ...facet.values.map((v) => ({ value: v, label: v })),
          ]"
          @update:model-value="(val) => setAttributeFilter(facet.key, val)"
        />
      </div>
    </BaseCard>

    <div
      v-if="errorMessage"
      role="alert"
      class="rounded-control bg-status-danger-bg p-4 text-sm font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <SkeletonRegion v-else-if="isInitialLoading" :label="t('Loading marketplace catalog...')">
      <ProductGridSkeleton />
    </SkeletonRegion>

    <template v-else-if="displayedItems.length > 0">
      <div
        :aria-busy="isRefreshing"
        :class="[
          'grid grid-cols-1 gap-4 transition-opacity duration-150 md:grid-cols-2 xl:grid-cols-3',
          isRefreshing ? 'opacity-65' : 'opacity-100',
        ]"
      >
        <ProductCard v-for="item in displayedItems" :key="item.id" :product="item" />
      </div>

      <div
        v-if="paginationMode === 'offset' && paged && paged.totalPages > 1"
        class="flex flex-wrap items-center justify-between gap-3 rounded-card border border-line-subtle bg-surface-card px-4 py-3 text-sm sm:px-5"
      >
        <span class="text-ink-secondary">
          {{ t('Page') }} <span class="font-mono tabular-nums">{{ paged.page }}</span> {{ t('of') }}
          <span class="font-mono tabular-nums">{{ paged.totalPages }}</span>
          (<span class="font-mono tabular-nums">{{ paged.totalCount }}</span> {{ t('products') }})
        </span>
        <div class="flex items-center gap-2">
          <BaseButton
            variant="secondary"
            size="sm"
            :disabled="paged.page <= 1"
            @click="goToPage(paged.page - 1)"
          >
            {{ t('Previous') }}
          </BaseButton>
          <BaseButton
            variant="secondary"
            size="sm"
            :disabled="paged.page >= paged.totalPages"
            @click="goToPage(paged.page + 1)"
          >
            {{ t('Next') }}
          </BaseButton>
        </div>
      </div>

      <div
        v-else-if="paginationMode === 'cursor'"
        ref="infiniteSentinelRef"
        class="flex items-center justify-center py-4"
      >
        <BaseButton
          v-if="hasMoreCursor"
          variant="secondary"
          size="sm"
          :loading="isLoadingMoreCursor"
          @click="loadMoreCursor"
        >
          {{ t('Load More (UUIDv7 Cursor)') }}
        </BaseButton>
        <span v-else class="text-xs text-ink-muted">
          {{ t('Reached end of cursor stream ({count} loaded)', { count: cursorItems.length }) }}
        </span>
      </div>
    </template>

    <BaseCard v-else>
      <div class="py-8 text-center">
        <h2 class="text-base font-bold text-ink-primary">{{ t('No active products match your filter') }}</h2>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Try clearing your search or JSONB spec filters to browse all verified products.') }}
        </p>
      </div>
    </BaseCard>
  </div>
</template>
