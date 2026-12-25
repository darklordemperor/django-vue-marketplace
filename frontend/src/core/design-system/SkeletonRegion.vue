<script setup lang="ts">
defineProps<{
  /** Read out by screen readers, which skip the grey shapes. */
  label: string
}>()
</script>

<template>
  <div role="status" class="relative">
    <span class="sr-only">{{ label }}</span>
    <div aria-hidden="true" class="flex flex-col gap-6">
      <slot />
    </div>
  </div>
</template>
