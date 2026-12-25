<script setup lang="ts">
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Checking vendor store status...')">
    <div class="flex flex-col gap-4">
      <div v-for="field in 2" :key="field" class="flex flex-col gap-2">
        <BaseSkeleton class="h-4 w-36" />
        <BaseSkeleton class="h-11 w-full" />
      </div>
      <BaseSkeleton class="h-24 w-full" />
      <BaseSkeleton class="h-10 w-full" />
    </div>
  </SkeletonRegion>
</template>
