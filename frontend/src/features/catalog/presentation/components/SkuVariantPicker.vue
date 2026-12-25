<script setup lang="ts">
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import type { ProductSku } from '../../domain/entities/catalog'

const selectedSkuId = defineModel<string>({ required: true })

defineProps<{
  skus: readonly ProductSku[]
}>()

function formatAttributes(attrs: Readonly<Record<string, string>>): string {
  const entries = Object.entries(attrs)
  if (entries.length === 0) {
    return t('Standard Edition')
  }
  return entries.map(([k, v]) => `${k}: ${v}`).join(' • ')
}
</script>

<template>
  <div class="flex flex-col gap-2.5">
    <span class="text-sm font-semibold text-ink-primary">{{ t('Select SKU Variant') }}</span>
    <div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
      <button
        v-for="sku in skus"
        :key="sku.id"
        type="button"
        :class="[
          'flex flex-col items-start gap-1.5 rounded-control border p-3.5 text-left transition',
          selectedSkuId === sku.id
            ? 'border-brand-600 bg-brand-50/50 ring-2 ring-brand-600/20'
            : 'border-line-strong bg-surface-card hover:border-brand-500',
        ]"
        @click="selectedSkuId = sku.id"
      >
        <div class="flex w-full items-center justify-between gap-2">
          <span class="font-mono text-xs font-bold tracking-wide tabular-nums text-ink-muted uppercase">
            {{ sku.skuCode }}
          </span>
          <BaseBadge :variant="sku.availableQty > 0 ? 'success' : 'danger'">
            {{ sku.availableQty > 0 ? t('{count} left', { count: sku.availableQty }) : t('Sold out') }}
          </BaseBadge>
        </div>
        <span class="text-sm font-medium text-ink-primary">
          {{ formatAttributes(sku.attributes) }}
        </span>
        <span class="font-mono text-base font-bold tabular-nums text-brand-700">
          {{ formatSatangToThb(sku.priceSatang) }}
        </span>
      </button>
    </div>
  </div>
</template>
