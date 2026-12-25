<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
import ProductGridSkeleton from '@/features/catalog/presentation/components/ProductGridSkeleton.vue'
</script>

<template>
  <SkeletonRegion :label="t('Loading verified vendor storefront...')">
    <BaseCard>
      <div class="flex flex-col gap-3">
        <BaseSkeleton class="h-5 w-72" />
        <BaseSkeleton class="h-7 w-52" />
        <BaseSkeleton class="h-4 w-2/3" />
      </div>
    </BaseCard>
    <ProductGridSkeleton />
  </SkeletonRegion>
</template>
