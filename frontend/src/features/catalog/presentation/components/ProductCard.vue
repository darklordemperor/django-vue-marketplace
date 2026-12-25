<script setup lang="ts">
import { RouterLink } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { ProductSummary } from '../../domain/entities/catalog'
import { useWishlistStore } from '../stores/wishlist.store'

const props = defineProps<{
  product: ProductSummary
}>()

const authStore = useAuthStore()
const wishlistStore = useWishlistStore()

async function handleToggleWishlist(): Promise<void> {
  await wishlistStore.toggleWishlist(props.product.id)
}
</script>

<template>
  <BaseCard class="flex h-full min-w-0 flex-col transition hover:-translate-y-0.5 hover:border-brand-500/60">
    <div class="flex min-w-0 flex-1 flex-col gap-3">
      <div class="relative aspect-[16/9] w-full overflow-hidden rounded-control border border-line-subtle bg-surface-muted">
        <RouterLink :to="`/products/${product.slug}`" class="block h-full w-full">
          <img
            v-if="product.primaryImageUrl"
            :src="product.primaryImageUrl"
            :alt="product.name"
            loading="lazy"
            class="h-full w-full object-cover transition duration-200 hover:scale-[1.02]"
          />
          <div
            v-else
            class="flex h-full w-full flex-col items-center justify-center gap-1.5 bg-gradient-to-br from-surface-muted via-surface-card to-surface-muted px-4 text-center"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              stroke-width="1.5"
              aria-hidden="true"
              class="size-7 text-ink-muted/60"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                d="m21 7.5-9-5.25L3 7.5m18 0-9 5.25m9-5.25v9l-9 5.25M3 7.5l9 5.25M3 7.5v9l9 5.25m0-9v9"
              />
            </svg>
            <span class="font-mono text-[10px] font-semibold tracking-wider text-ink-muted uppercase">
              {{ product.categoryName }}
            </span>
          </div>
        </RouterLink>

        <button
          v-if="authStore.isAuthenticated"
          type="button"
          :aria-label="wishlistStore.isSaved(product.id) ? t('Remove from wishlist') : t('Save to wishlist')"
          :class="[
            'absolute top-2 right-2 flex size-8 items-center justify-center rounded-full border border-line-subtle bg-surface-card/90 shadow-xs backdrop-blur-xs transition hover:scale-105',
            wishlistStore.isSaved(product.id)
              ? 'text-status-danger-solid'
              : 'text-ink-muted hover:text-status-danger-solid',
          ]"
          @click.stop="handleToggleWishlist"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            :fill="wishlistStore.isSaved(product.id) ? 'currentColor' : 'none'"
            stroke="currentColor"
            stroke-width="1.6"
            aria-hidden="true"
            class="size-4"
          >
            <path
              d="m9.653 16.915-.005-.003-.019-.01a20.759 20.759 0 0 1-1.162-.682 22.045 22.045 0 0 1-2.582-1.9C4.045 12.733 2 10.352 2 7.5a4.5 4.5 0 0 1 8-2.828A4.5 4.5 0 0 1 18 7.5c0 2.852-2.044 5.233-3.885 6.82a22.049 22.049 0 0 1-3.744 2.582l-.019.01-.005.003h-.002a.739.739 0 0 1-.69.001l-.002-.001Z"
            />
          </svg>
        </button>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-1.5">
        <BaseBadge variant="brand">{{ product.categoryName }}</BaseBadge>
        <BaseBadge :variant="product.totalAvailableQty > 0 ? 'success' : 'danger'">
          {{
            product.totalAvailableQty > 0
              ? t('{count} in stock', { count: product.totalAvailableQty })
              : t('Out of stock')
          }}
        </BaseBadge>
      </div>

      <div class="min-w-0">
        <RouterLink :to="`/products/${product.slug}`" class="block">
          <h3
            class="line-clamp-1 py-0.5 text-base leading-relaxed font-bold text-ink-primary transition hover:text-brand-600"
          >
            {{ product.name }}
          </h3>
        </RouterLink>
        <p class="mt-0.5 truncate text-xs font-medium text-ink-muted">
          {{ t('Sold by') }}
          <RouterLink
            v-if="product.storeSlug"
            :to="`/stores/${product.storeSlug}`"
            class="text-ink-secondary underline-offset-2 hover:text-brand-600 hover:underline"
          >
            {{ product.storeName }}
          </RouterLink>
          <span v-else>{{ product.storeName }}</span>
        </p>
      </div>

      <div
        class="mt-auto flex flex-wrap items-baseline justify-between gap-2 border-t border-line-subtle pt-3"
      >
        <div class="whitespace-nowrap">
          <span class="mr-1 text-xs text-ink-muted">{{ t('From') }}</span>
          <span class="font-mono text-lg font-bold tabular-nums text-brand-700">
            {{ formatSatangToThb(product.minPriceSatang) }}
          </span>
        </div>
        <span class="text-xs font-medium whitespace-nowrap text-ink-secondary">
          {{ product.skuCount === 1 ? t('1 variant') : t('{count} variants', { count: product.skuCount }) }}
        </span>
      </div>
    </div>
  </BaseCard>
</template>
