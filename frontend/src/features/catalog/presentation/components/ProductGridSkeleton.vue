<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'

withDefaults(
  defineProps<{
    count?: number
  }>(),
  {
    count: 6,
  },
)
</script>

<template>
  <!-- Same grid and card shape as ProductCard, so nothing jumps when the products arrive -->
  <div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
    <BaseCard v-for="card in count" :key="card">
      <div class="flex flex-col gap-3">
        <BaseSkeleton class="aspect-[16/9] w-full" />
        <div class="flex justify-between gap-2">
          <BaseSkeleton class="h-5 w-28" />
          <BaseSkeleton class="h-5 w-20" />
        </div>
        <div class="flex flex-col gap-2">
          <BaseSkeleton class="h-5 w-3/4" />
          <BaseSkeleton class="h-3 w-1/2" />
        </div>
        <div class="flex items-center justify-between gap-2 border-t border-line-subtle pt-3">
          <BaseSkeleton class="h-6 w-28" />
          <BaseSkeleton class="h-3 w-16" />
        </div>
      </div>
    </BaseCard>
  </div>
</template>
