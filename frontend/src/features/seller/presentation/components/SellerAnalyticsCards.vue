<script setup lang="ts">
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import type { SellerAnalytics } from '@/features/orders/domain/entities/order'

defineProps<{
  analytics: SellerAnalytics
}>()
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        Settled Store Revenue
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-brand-700">
        {{ formatSatangToThb(analytics.grossPaidRevenueSatang) }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        Across {{ analytics.totalSubOrders }} total shipments
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        Awaiting Pack / Ship
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
        {{ analytics.awaitingFulfillmentCount }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        {{ analytics.shippedCount }} in transit • {{ analytics.deliveredCount }} delivered
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        Inventory Units
      </span>
      <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
        {{ analytics.totalAvailableUnits }}
      </div>
      <p class="mt-1 text-xs text-ink-secondary">
        {{ analytics.totalSkus }} SKUs • {{ analytics.totalReservedUnits }} reserved
      </p>
    </BaseCard>

    <BaseCard>
      <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
        Stock Health Alerts
      </span>
      <div class="mt-2 flex flex-wrap items-center gap-2">
        <BaseBadge :variant="analytics.outOfStockSkusCount > 0 ? 'danger' : 'success'">
          {{ analytics.outOfStockSkusCount }} Sold Out
        </BaseBadge>
        <BaseBadge :variant="analytics.lowStockSkusCount > 0 ? 'warning' : 'neutral'">
          {{ analytics.lowStockSkusCount }} Low (&le;3)
        </BaseBadge>
      </div>
      <p class="mt-2 text-xs text-ink-secondary">
        {{ analytics.cancelledOrRefundedCount }} cancelled / refunded
      </p>
    </BaseCard>
  </div>
</template>
