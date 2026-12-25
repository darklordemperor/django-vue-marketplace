<script setup lang="ts">
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import type { SellerAnalytics } from '@/features/orders/domain/entities/order'

defineProps<{
  analytics: SellerAnalytics
}>()
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        {{ t('Settled Store Revenue') }}
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-brand-700">
        {{ formatSatangToThb(analytics.grossPaidRevenueSatang) }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        {{ t('Across {totalSubOrders} total shipments', { totalSubOrders: analytics.totalSubOrders }) }}
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        {{ t('Awaiting Pack / Ship') }}
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
        {{ analytics.awaitingFulfillmentCount }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        {{ t('{shippedCount} in transit • {deliveredCount} delivered', { shippedCount: analytics.shippedCount, deliveredCount: analytics.deliveredCount }) }}
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        {{ t('Inventory Units') }}
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
        {{ analytics.totalAvailableUnits }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        {{ t('{totalSkus} SKUs • {totalReservedUnits} reserved', { totalSkus: analytics.totalSkus, totalReservedUnits: analytics.totalReservedUnits }) }}
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        {{ t('Stock Health Alerts') }}
      </span>
      <div class="mt-2 flex flex-wrap items-center gap-2">
        <BaseBadge :variant="analytics.outOfStockSkusCount > 0 ? 'danger' : 'success'">
          {{ t('{outOfStockSkusCount} Sold Out', { outOfStockSkusCount: analytics.outOfStockSkusCount }) }}
        </BaseBadge>
        <BaseBadge :variant="analytics.lowStockSkusCount > 0 ? 'warning' : 'neutral'">
          {{ t('{lowStockSkusCount} Low (≤3)', { lowStockSkusCount: analytics.lowStockSkusCount }) }}
        </BaseBadge>
      </div>
      <p class="mt-2 text-xs text-ink-secondary">
        {{ t('{cancelledOrRefundedCount} cancelled / refunded', { cancelledOrRefundedCount: analytics.cancelledOrRefundedCount }) }}
      </p>
    </BaseCard>
  </div>
</template>
