<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import type { FlashSaleItem } from '../../domain/entities/catalog'
import { useCountdown } from '../composables/useCountdown'

const props = defineProps<{
  items: readonly FlashSaleItem[]
}>()

const primaryEndsAt = computed(() => props.items[0]?.endsAt ?? null)
const { formatted: countdownLabel } = useCountdown(primaryEndsAt)
</script>

<template>
  <BaseCard v-if="items.length > 0">
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-2.5">
          <BaseBadge variant="danger">{{ t('FLASH SALE') }}</BaseBadge>
          <h2 class="text-base font-bold text-ink-primary">
            {{ items[0]?.campaignName ?? t('Limited-Time Studio Drops') }}
          </h2>
        </div>
        <div class="flex items-center gap-2 text-xs font-medium text-ink-secondary">
          <span>{{ t('Ends in') }}</span>
          <span
            class="rounded-control bg-status-danger-bg px-2.5 py-1 font-mono text-sm font-bold tabular-nums text-status-danger-fg"
          >
            {{ countdownLabel }}
          </span>
        </div>
      </div>
    </template>

    <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
      <RouterLink
        v-for="deal in items"
        :key="deal.id"
        :to="`/products/${deal.productSlug}`"
        class="group flex flex-col justify-between gap-3 rounded-card border border-line-subtle bg-surface-subtle p-4 transition-colors hover:border-brand-600"
      >
        <div class="flex flex-col gap-1.5">
          <div class="flex items-center justify-between gap-2">
            <BaseBadge variant="danger">{{ t('-{discountPercent}% OFF', { discountPercent: deal.discountPercent }) }}</BaseBadge>
            <code class="text-[11px] text-ink-muted">{{ deal.skuCode }}</code>
          </div>
          <h3 class="line-clamp-2 text-sm font-bold text-ink-primary group-hover:text-brand-600">
            {{ deal.productName }}
          </h3>
        </div>

        <div class="flex flex-col gap-2">
          <div class="flex items-baseline gap-2">
            <span class="font-mono text-lg font-bold tabular-nums text-brand-700">
              {{ formatSatangToThb(deal.salePriceSatang) }}
            </span>
            <span class="font-mono text-xs tabular-nums text-ink-muted line-through">
              {{ formatSatangToThb(deal.originalPriceSatang) }}
            </span>
          </div>

          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-[11px] text-ink-secondary">
              <span>{{ t('Redis Quota') }}</span>
              <span class="font-mono font-semibold tabular-nums">
                {{ t('{remainingQuota} / {quotaLimit} left', { remainingQuota: deal.remainingQuota, quotaLimit: deal.quotaLimit }) }}
              </span>
            </div>
            <div class="h-1.5 w-full overflow-hidden rounded-full bg-surface-muted">
              <div
                class="h-full rounded-full bg-brand-600 transition-all"
                :style="{
                  width: `${Math.max(8, Math.round((deal.remainingQuota / Math.max(1, deal.quotaLimit)) * 100))}%`,
                }"
              />
            </div>
          </div>
        </div>
      </RouterLink>
    </div>
  </BaseCard>
</template>
