<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import type { PagedProducts } from '@/features/catalog/domain/entities/catalog'
import ProductCard from '@/features/catalog/presentation/components/ProductCard.vue'
import type { PublicVendorStore } from '../../domain/entities/vendor'

const route = useRoute()

const store = ref<PublicVendorStore | null>(null)
const paged = ref<PagedProducts | null>(null)
const currentPage = ref(1)
const isLoading = ref(true)
const errorMessage = ref<string | null>(null)

async function loadStorefront(page = 1): Promise<void> {
  const slug = String(route.params.slug ?? '').trim()
  if (!slug) {
    errorMessage.value = t('Store not found.')
    isLoading.value = false
    return
  }
  isLoading.value = true
  errorMessage.value = null
  try {
    const { vendorRepository, searchCatalogUseCase } = getContainer()
    const [storeProfile, productsPage] = await Promise.all([
      vendorRepository.getPublicStoreBySlug(slug),
      searchCatalogUseCase.execute({
        storeSlug: slug,
        page,
        pageSize: 12,
      }),
    ])
    store.value = storeProfile
    paged.value = productsPage
    currentPage.value = page
  } catch (err) {
    store.value = null
    paged.value = null
    errorMessage.value =
      err instanceof AppError && err.status === 404
        ? t('This vendor storefront could not be found or is no longer active.')
        : t('Unable to load vendor storefront.')
  } finally {
    isLoading.value = false
  }
}

watch(
  () => route.params.slug,
  () => {
    void loadStorefront(1)
  },
)

onMounted(() => {
  void loadStorefront(1)
})
</script>

<template>
  <div class="flex min-w-0 flex-col gap-6">
    <div>
      <RouterLink to="/" class="text-sm font-medium text-brand-600 hover:text-brand-700">
        {{ t('← Back to Marketplace') }}
      </RouterLink>
    </div>

    <div v-if="isLoading" class="py-12 text-center text-sm text-ink-secondary">
      {{ t('Loading verified vendor storefront...') }}
    </div>

    <BaseCard v-else-if="errorMessage">
      <div class="py-8 text-center">
        <h1 class="text-lg font-bold text-ink-primary">{{ t('Storefront Unavailable') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">{{ errorMessage }}</p>
        <div class="mt-4">
          <RouterLink to="/">
            <BaseButton variant="secondary">{{ t('Return to Catalog') }}</BaseButton>
          </RouterLink>
        </div>
      </div>
    </BaseCard>

    <template v-else-if="store">
      <BaseCard>
        <div class="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-2">
              <BaseBadge variant="success">{{ t('Verified Storefront') }}</BaseBadge>
              <BaseBadge variant="neutral">
                {{ t('{activeProductCount} Active Products', { activeProductCount: store.activeProductCount }) }}
              </BaseBadge>
              <BaseBadge variant="neutral">
                {{
                  store.shippingFeeSatang === 0
                    ? t('Free shipping')
                    : t('Shipping {amount}', { amount: formatSatangToThb(store.shippingFeeSatang) })
                }}
              </BaseBadge>
              <BaseBadge
                v-if="store.shippingFeeSatang > 0 && store.freeShippingFromSatang !== null"
                variant="neutral"
              >
                {{ t('Free shipping from {amount}', { amount: formatSatangToThb(store.freeShippingFromSatang) }) }}
              </BaseBadge>
            </div>
            <h1 class="mt-2 text-2xl font-bold text-ink-primary">{{ store.storeName }}</h1>
            <p class="mt-1 text-sm text-ink-secondary">
              {{ store.description || t('Official verified seller on DVM Marketplace.') }}
            </p>
          </div>
          <span class="font-mono text-xs text-ink-muted">/stores/{{ store.slug }}</span>
        </div>
      </BaseCard>

      <div
        v-if="paged && paged.items.length > 0"
        class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
      >
        <ProductCard v-for="item in paged.items" :key="item.id" :product="item" />
      </div>

      <BaseCard v-else>
        <p class="py-6 text-center text-sm text-ink-secondary">
          {{ t('This store has no published products yet.') }}
        </p>
      </BaseCard>

      <div
        v-if="paged && paged.totalPages > 1"
        class="flex flex-wrap items-center justify-between gap-3 rounded-card border border-line-subtle bg-surface-card px-4 py-3 text-sm"
      >
        <span class="text-ink-secondary">
          {{ t('Page') }} <span class="font-mono tabular-nums">{{ paged.page }}</span> {{ t('of') }}
          <span class="font-mono tabular-nums">{{ paged.totalPages }}</span>
        </span>
        <div class="flex items-center gap-2">
          <BaseButton
            variant="secondary"
            size="sm"
            :disabled="paged.page <= 1"
            @click="loadStorefront(paged.page - 1)"
          >
            {{ t('Previous') }}
          </BaseButton>
          <BaseButton
            variant="secondary"
            size="sm"
            :disabled="paged.page >= paged.totalPages"
            @click="loadStorefront(paged.page + 1)"
          >
            {{ t('Next') }}
          </BaseButton>
        </div>
      </div>
    </template>
  </div>
</template>
