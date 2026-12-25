<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading checkout...')">
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-3">
      <BaseCard class="lg:col-span-2">
        <template #header>
          <BaseSkeleton class="h-6 w-64" />
        </template>
        <div class="flex flex-col gap-5">
          <BaseSkeleton class="h-20 w-full sm:w-1/2" />
          <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
            <BaseSkeleton v-for="field in 4" :key="field" class="h-11 w-full" />
          </div>
          <BaseSkeleton class="h-11 w-full" />
        </div>
      </BaseCard>
      <div class="flex flex-col gap-4">
        <BaseCard>
          <template #header>
            <BaseSkeleton class="h-5 w-28" />
          </template>
          <BaseSkeleton class="h-9 w-full" />
        </BaseCard>
        <BaseCard>
          <template #header>
            <BaseSkeleton class="h-5 w-48" />
          </template>
          <div class="flex flex-col gap-3">
            <BaseSkeleton class="h-24 w-full" />
            <BaseSkeleton v-for="line in 3" :key="line" class="h-4 w-full" />
          </div>
        </BaseCard>
      </div>
    </div>
  </SkeletonRegion>
</template>
