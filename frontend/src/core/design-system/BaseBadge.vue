<script setup lang="ts">
export type BadgeVariant = 'brand' | 'success' | 'warning' | 'danger' | 'neutral'

withDefaults(
  defineProps<{
    variant?: BadgeVariant
  }>(),
  {
    variant: 'neutral',
  },
)

const BADGE_VARIANTS: Record<BadgeVariant, string> = {
  brand: 'bg-brand-50 text-brand-700',
  success: 'bg-status-success-bg text-status-success-fg',
  warning: 'bg-status-warning-bg text-status-warning-fg',
  danger: 'bg-status-danger-bg text-status-danger-fg',
  neutral: 'bg-surface-muted text-ink-secondary',
}
</script>

<template>
  <span
    :class="[
      'inline-flex shrink-0 items-center rounded-full px-2.5 py-0.5 text-xs font-semibold tracking-wide whitespace-nowrap uppercase',
      BADGE_VARIANTS[variant],
    ]"
  >
    <slot />
  </span>
</template>
