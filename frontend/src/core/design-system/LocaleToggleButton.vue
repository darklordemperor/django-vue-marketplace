<script setup lang="ts">
import { useLocale } from '@/core/i18n'

const { locale, toggleLocale } = useLocale()
</script>

<template>
  <!-- Each label is in the language it switches to, so its readers can find it -->
  <button
    type="button"
    :aria-label="locale === 'en' ? 'เปลี่ยนเป็นภาษาไทย' : 'Switch to English'"
    :lang="locale === 'en' ? 'th' : 'en'"
    class="inline-flex items-center rounded-control border border-line-strong bg-surface-card px-2.5 py-1.5 text-xs font-semibold text-ink-secondary transition hover:bg-surface-muted hover:text-ink-primary"
    @click="toggleLocale"
  >
    {{ locale === 'en' ? 'ไทย' : 'EN' }}
  </button>
</template>
