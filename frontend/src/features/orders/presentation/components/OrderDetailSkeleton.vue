<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading order details...')">
    <BaseCard>
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div class="flex min-w-0 flex-1 flex-col gap-2">
          <BaseSkeleton class="h-6 w-60" />
          <BaseSkeleton class="h-3 w-4/5" />
        </div>
        <BaseSkeleton class="h-8 w-32" />
      </div>
    </BaseCard>
    <div class="grid grid-cols-1 gap-5 lg:grid-cols-3">
      <div class="flex flex-col gap-4 lg:col-span-2">
        <BaseSkeleton class="h-5 w-48" />
        <BaseCard>
          <template #header>
            <BaseSkeleton class="h-5 w-44" />
          </template>
          <SkeletonRows :rows="2" />
        </BaseCard>
      </div>
      <div>
        <BaseCard>
          <template #header>
            <BaseSkeleton class="h-5 w-40" />
          </template>
          <SkeletonRows :rows="1" />
        </BaseCard>
      </div>
    </div>
  </SkeletonRegion>
</template>
