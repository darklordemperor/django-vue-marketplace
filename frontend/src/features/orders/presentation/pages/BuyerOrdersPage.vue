<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import BaseBadge, { type BadgeVariant } from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { formatSatangToThb } from '@/core/format/money'
import type { OrderDetail, OrderStatus } from '../../domain/entities/order'

const orders = ref<readonly OrderDetail[]>([])
const isLoading = ref(true)

function badgeForStatus(status: OrderStatus): BadgeVariant {
  switch (status) {
    case 'paid':
      return 'success'
    case 'pending_payment':
      return 'warning'
    case 'refunded':
      return 'brand'
    default:
      return 'danger'
  }
}

onMounted(async () => {
  isLoading.value = true
  try {
    const { orderRepository } = getContainer()
    orders.value = await orderRepository.listBuyerOrders()
  } finally {
    isLoading.value = false
  }
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-2xl font-bold text-ink-primary">My Orders</h1>
      <p class="mt-1 text-sm text-ink-secondary">
        Track payments, refunds, and per-seller shipment sub-orders.
      </p>
    </div>

    <div v-if="isLoading" class="py-10 text-center text-sm text-ink-secondary">
      Loading your orders...
    </div>

    <BaseCard v-else-if="orders.length === 0">
      <p class="py-6 text-center text-sm text-ink-secondary">
        You have not placed any orders yet.
      </p>
    </BaseCard>

    <div v-else class="flex flex-col gap-4">
      <RouterLink
        v-for="ord in orders"
        :key="ord.id"
        :to="`/orders/${ord.id}`"
        class="block transition hover:-translate-y-0.5"
      >
        <BaseCard>
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div class="flex items-center gap-2.5">
                <span class="font-mono text-base font-bold text-ink-primary">
                  {{ ord.orderNumber }}
                </span>
                <BaseBadge :variant="badgeForStatus(ord.status)">
                  {{ ord.status.replace('_', ' ') }}
                </BaseBadge>
              </div>
              <p class="mt-1 text-xs text-ink-muted">
                Split across {{ ord.subOrders.length }}
                {{ ord.subOrders.length === 1 ? 'seller shipment' : 'seller shipments' }}
              </p>
            </div>

            <div class="text-right">
              <div class="text-lg font-bold text-brand-700">
                {{ formatSatangToThb(ord.totalSatang) }}
              </div>
              <span class="text-xs font-medium text-brand-600">View Details &rarr;</span>
            </div>
          </div>
        </BaseCard>
      </RouterLink>
    </div>
  </div>
</template>
