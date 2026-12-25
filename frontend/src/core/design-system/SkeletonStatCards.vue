<script setup lang="ts">
import BaseCard from './BaseCard.vue'
import BaseSkeleton from './BaseSkeleton.vue'
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <BaseCard v-for="card in 4" :key="card">
      <div class="flex flex-col gap-2.5">
        <BaseSkeleton class="h-3 w-1/2" />
        <BaseSkeleton class="h-7 w-3/4" />
        <BaseSkeleton class="h-3 w-2/3" />
      </div>
    </BaseCard>
  </div>
</template>
