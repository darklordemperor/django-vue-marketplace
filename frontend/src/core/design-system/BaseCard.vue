<script setup lang="ts">
defineSlots<{
  header?: () => unknown
  default?: () => unknown
  footer?: () => unknown
}>()
</script>

<template>
  <section class="min-w-0 rounded-card border border-line-subtle bg-surface-card shadow-card">
    <header v-if="$slots.header" class="border-b border-line-subtle px-4 py-3.5 sm:px-6 sm:py-4">
      <slot name="header" />
    </header>
    <div class="p-4 sm:p-6">
      <slot />
    </div>
    <footer
      v-if="$slots.footer"
      class="border-t border-line-subtle bg-surface-muted px-4 py-3.5 sm:px-6 sm:py-4"
    >
      <slot name="footer" />
    </footer>
  </section>
</template>
