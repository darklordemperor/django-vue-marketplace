<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import SkeletonStatCards from '@/core/design-system/SkeletonStatCards.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading Seller Studio...')">
    <SkeletonStatCards />
    <BaseCard>
      <template #header>
        <BaseSkeleton class="h-5 w-72" />
      </template>
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-5">
        <BaseSkeleton v-for="box in 5" :key="box" class="h-16 w-full" />
      </div>
    </BaseCard>
    <BaseCard v-for="panel in 2" :key="panel">
      <template #header>
        <BaseSkeleton class="h-5 w-56" />
      </template>
      <SkeletonRows />
    </BaseCard>
  </SkeletonRegion>
</template>
