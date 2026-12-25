<script setup lang="ts">
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t } from '@/core/i18n'
import type {
  ExpiredOrdersSweepResult,
  PlatformAdminAnalytics,
} from '@/features/orders/domain/entities/order'

defineProps<{
  analytics: PlatformAdminAnalytics
  lastSweep: ExpiredOrdersSweepResult | null
  sweeping: boolean
  canTriggerSweep: boolean
}>()

const emit = defineEmits<{
  sweep: []
}>()
</script>

<template>
  <div class="flex flex-col gap-4">
    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <BaseCard>
        <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          {{ t('Platform Paid GMV') }}
        </span>
        <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-brand-700">
          {{ formatSatangToThb(analytics.paidGmvSatang) }}
        </div>
        <p class="mt-1 text-xs text-ink-secondary">
          {{ t('{paidOrdersCount} paid of {totalOrdersCount} orders', { paidOrdersCount: analytics.paidOrdersCount, totalOrdersCount: analytics.totalOrdersCount }) }}
        </p>
      </BaseCard>

      <BaseCard>
        <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          {{ t('Unpaid Reservations') }}
        </span>
        <div class="mt-1.5 flex items-baseline gap-2">
          <span class="font-mono text-2xl font-bold tabular-nums text-ink-primary">
            {{ analytics.pendingPaymentOrdersCount }}
          </span>
          <BaseBadge :variant="analytics.overdueUnpaidOrdersCount > 0 ? 'danger' : 'success'">
            {{ t('{overdueUnpaidOrdersCount} overdue', { overdueUnpaidOrdersCount: analytics.overdueUnpaidOrdersCount }) }}
          </BaseBadge>
        </div>
        <p class="mt-1 text-xs text-ink-secondary">
          {{ t('{refundedOrdersCount} refunded • {cancelledOrdersCount} cancelled', { refundedOrdersCount: analytics.refundedOrdersCount, cancelledOrdersCount: analytics.cancelledOrdersCount }) }}
        </p>
      </BaseCard>

      <BaseCard>
        <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          {{ t('Vendor Ecosystem') }}
        </span>
        <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
          {{ analytics.approvedStoresCount }}
          <span class="font-sans text-sm font-normal text-ink-secondary">{{ t('approved') }}</span>
        </div>
        <p class="mt-1 text-xs text-ink-secondary">
          {{ t('{pendingStoresCount} pending • {suspendedStoresCount} suspended', { pendingStoresCount: analytics.pendingStoresCount, suspendedStoresCount: analytics.suspendedStoresCount }) }}
        </p>
      </BaseCard>

      <BaseCard>
        <span class="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          {{ t('Active Catalog') }}
        </span>
        <div class="mt-1.5 font-mono text-2xl font-bold tabular-nums text-ink-primary">
          {{ analytics.activeProductsCount }}
          <span class="font-sans text-sm font-normal text-ink-secondary">{{ t('products') }}</span>
        </div>
        <p class="mt-1 text-xs text-ink-secondary">
          {{ t('Across {activeCategoriesCount} active categories', { activeCategoriesCount: analytics.activeCategoriesCount }) }}
        </p>
      </BaseCard>
    </div>

    <BaseCard v-if="canTriggerSweep">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-sm font-bold text-ink-primary">
            {{ t('Reservation TTL Expiry Worker (Celery Beat + Manual Trigger)') }}
          </h2>
          <p class="mt-0.5 text-xs text-ink-secondary">
            {{ t('Automatically cancels unpaid orders older than 15 minutes and releases reserved SKU stock back to available inventory.') }}
          </p>
          <p v-if="lastSweep" class="mt-1.5 text-xs font-semibold text-status-success-fg">
            {{ t('Last sweep expired {expiredCount} orders', { expiredCount: lastSweep.expiredCount }) }}
            <span v-if="lastSweep.expiredOrderNumbers.length > 0">
              ({{ lastSweep.expiredOrderNumbers.join(', ') }})
            </span>
          </p>
        </div>

        <BaseButton variant="secondary" size="sm" :loading="sweeping" @click="emit('sweep')">
          {{ t('Sweep Overdue Reservations Now') }}
        </BaseButton>
      </div>
    </BaseCard>
  </div>
</template>
