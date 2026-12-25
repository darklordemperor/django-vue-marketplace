<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading your orders...')">
    <div class="flex flex-col gap-4">
      <BaseCard v-for="card in 4" :key="card">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div class="flex flex-col gap-2">
            <BaseSkeleton class="h-5 w-56" />
            <BaseSkeleton class="h-3 w-40" />
          </div>
          <div class="flex flex-col items-end gap-2">
            <BaseSkeleton class="h-6 w-28" />
            <BaseSkeleton class="h-3 w-20" />
          </div>
        </div>
      </BaseCard>
    </div>
  </SkeletonRegion>
</template>
