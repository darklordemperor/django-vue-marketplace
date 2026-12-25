<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading your cart...')">
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
      <BaseCard class="lg:col-span-2">
        <template #header>
          <BaseSkeleton class="h-5 w-44" />
        </template>
        <SkeletonRows :rows="3" />
      </BaseCard>
      <div>
        <BaseCard>
          <template #header>
            <BaseSkeleton class="h-5 w-40" />
          </template>
          <div class="flex flex-col gap-3">
            <BaseSkeleton v-for="line in 4" :key="line" class="h-4 w-full" />
            <BaseSkeleton class="mt-3 h-10 w-full" />
          </div>
        </BaseCard>
      </div>
    </div>
  </SkeletonRegion>
</template>
