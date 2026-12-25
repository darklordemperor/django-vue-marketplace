<script setup lang="ts">
import BaseSkeleton from './BaseSkeleton.vue'

withDefaults(
  defineProps<{
    rows?: number
  }>(),
  {
    rows: 4,
  },
)
</script>

<template>
  <div aria-hidden="true" class="divide-y divide-line-subtle">
    <div v-for="row in rows" :key="row" class="flex items-center justify-between gap-4 py-3.5">
      <div class="flex min-w-0 flex-1 flex-col gap-2">
        <BaseSkeleton class="h-4 w-2/5" />
        <BaseSkeleton class="h-3 w-3/5" />
      </div>
      <BaseSkeleton class="h-6 w-20 shrink-0" />
    </div>
  </div>
</template>
