<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
import ProductCard from '../components/ProductCard.vue'
import ProductGridSkeleton from '../components/ProductGridSkeleton.vue'
import { useWishlistStore } from '../stores/wishlist.store'

const wishlistStore = useWishlistStore()

onMounted(() => {
  void wishlistStore.loadWishlist()
})
</script>

<template>
  <div class="flex min-w-0 flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold text-ink-primary">{{ t('Saved Wishlist') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Bookmark favorite products and receive automatic Outbox alerts when out-of-stock SKUs restock.') }}
        </p>
      </div>
      <RouterLink to="/">
        <BaseButton variant="secondary" size="sm">{{ t('Browse Catalog') }}</BaseButton>
      </RouterLink>
    </div>

    <SkeletonRegion v-if="wishlistStore.isLoading" :label="t('Loading saved items...')">
      <ProductGridSkeleton :count="3" />
    </SkeletonRegion>

    <BaseCard v-else-if="wishlistStore.entries.length === 0">
      <div class="py-8 text-center">
        <h2 class="text-base font-bold text-ink-primary">{{ t('Your wishlist is empty') }}</h2>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Click the heart icon on any product card to save it here.') }}
        </p>
      </div>
    </BaseCard>

    <div v-else class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
      <div v-for="entry in wishlistStore.entries" :key="entry.id" class="flex flex-col gap-2">
        <ProductCard :product="entry.product" />
        <div v-if="entry.notifyBackInStock" class="flex justify-end">
          <BaseBadge variant="warning">{{ t('Back-in-stock alert active') }}</BaseBadge>
        </div>
      </div>
    </div>
  </div>
</template>
