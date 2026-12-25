<script setup lang="ts">
import { t } from '@/core/i18n'
import BaseButton from './BaseButton.vue'

defineProps<{
  page: number
  totalPages: number
  totalCount: number
  itemLabel: string
  disabled?: boolean
}>()

const emit = defineEmits<{
  change: [page: number]
}>()
</script>

<template>
  <nav
    v-if="totalPages > 1"
    :aria-label="t('{items} pages', { items: itemLabel })"
    class="flex flex-wrap items-center justify-between gap-3 rounded-card border border-line-subtle bg-surface-card px-4 py-3 text-sm sm:px-5"
  >
    <span class="text-ink-secondary">
      {{ t('Page') }} <span class="font-mono tabular-nums">{{ page }}</span> {{ t('of') }}
      <span class="font-mono tabular-nums">{{ totalPages }}</span>
      (<span class="font-mono tabular-nums">{{ totalCount }}</span> {{ itemLabel }})
    </span>
    <div class="flex items-center gap-2">
      <BaseButton
        variant="secondary"
        size="sm"
        :disabled="disabled || page <= 1"
        @click="emit('change', page - 1)"
      >
        {{ t('Previous') }}
      </BaseButton>
      <BaseButton
        variant="secondary"
        size="sm"
        :disabled="disabled || page >= totalPages"
        @click="emit('change', page + 1)"
      >
        {{ t('Next') }}
      </BaseButton>
    </div>
  </nav>
</template>
