<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <!-- Fits every layout: it is shown before the router knows which page to open -->
  <SkeletonRegion :label="t('Loading page...')" class="min-h-screen bg-surface-page">
    <div class="border-b border-line-subtle bg-surface-card">
      <div class="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
        <BaseSkeleton class="h-6 w-40" />
        <BaseSkeleton class="h-8 w-28" />
      </div>
    </div>
    <div class="mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 sm:px-6">
      <BaseSkeleton class="h-7 w-56" />
      <BaseCard>
        <div class="flex flex-col gap-3">
          <BaseSkeleton class="h-4 w-1/3" />
          <BaseSkeleton class="h-4 w-2/3" />
          <BaseSkeleton class="h-32 w-full" />
        </div>
      </BaseCard>
    </div>
  </SkeletonRegion>
</template>
