<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { t } from '@/core/i18n'

const props = defineProps<{
  open: boolean
  title: string
}>()

const emit = defineEmits<{
  close: []
}>()

function onKeydown(event: KeyboardEvent): void {
  if (props.open && event.key === 'Escape') {
    emit('close')
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      role="dialog"
      aria-modal="true"
      :aria-label="title"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs"
      @click.self="emit('close')"
    >
      <div
        class="w-full max-w-md rounded-card border border-line-strong bg-surface-card p-6 shadow-card"
      >
        <div class="flex items-center justify-between gap-3 border-b border-line-subtle pb-3">
          <h2 class="text-base font-bold text-ink-primary">{{ title }}</h2>
          <button
            type="button"
            :aria-label="t('Close modal')"
            class="rounded-control p-1 text-ink-muted hover:bg-surface-muted hover:text-ink-primary"
            @click="emit('close')"
          >
            &times;
          </button>
        </div>
        <div class="mt-4">
          <slot />
        </div>
      </div>
    </div>
  </Teleport>
</template>
