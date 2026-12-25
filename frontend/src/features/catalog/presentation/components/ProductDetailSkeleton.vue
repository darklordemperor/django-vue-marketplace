<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading product details...')">
    <BaseCard>
      <div class="flex flex-col gap-6">
        <div class="flex justify-between gap-3">
          <BaseSkeleton class="h-5 w-48" />
          <BaseSkeleton class="h-5 w-24" />
        </div>
        <BaseSkeleton class="aspect-[16/9] max-h-96 w-full" />
        <div class="flex flex-col gap-2.5">
          <BaseSkeleton class="h-7 w-1/2" />
          <BaseSkeleton class="h-4 w-full" />
          <BaseSkeleton class="h-4 w-4/5" />
        </div>
        <BaseSkeleton class="h-20 w-full" />
        <div class="flex flex-wrap gap-3">
          <BaseSkeleton class="h-10 w-32" />
          <BaseSkeleton class="h-10 w-32" />
        </div>
        <div class="flex flex-wrap gap-3 border-t border-line-subtle pt-4">
          <BaseSkeleton class="h-10 w-20" />
          <BaseSkeleton class="h-10 w-32" />
          <BaseSkeleton class="h-10 w-28" />
        </div>
      </div>
    </BaseCard>
  </SkeletonRegion>
</template>
