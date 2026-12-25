<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseBadge, { type BadgeVariant } from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BasePagination from '@/core/design-system/BasePagination.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tLabel, tMessage } from '@/core/i18n'
import type { OrderDetail, OrderStatus, Page } from '../../domain/entities/order'

const route = useRoute()
const router = useRouter()

const ordersPage = ref<Page<OrderDetail> | null>(null)
const orders = computed(() => ordersPage.value?.items ?? [])
const isLoading = ref(true)
const errorMessage = ref<string | null>(null)
let latestRequestId = 0

// The page number lives in the URL so Back from an order returns to the same page
const requestedPage = computed(() => Math.max(1, Number(route.query.page) || 1))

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

async function loadPage(page: number): Promise<void> {
  const requestId = ++latestRequestId
  isLoading.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    const loaded = await orderRepository.listBuyerOrders(page)
    if (requestId === latestRequestId) ordersPage.value = loaded
  } catch (err) {
    if (requestId === latestRequestId) {
      errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Could not load your orders.')
    }
  } finally {
    if (requestId === latestRequestId) isLoading.value = false
  }
}

function goToPage(page: number): void {
  void router.push({ query: { ...route.query, page: page > 1 ? String(page) : undefined } })
}

watch(requestedPage, loadPage, { immediate: true })
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-2xl font-bold text-ink-primary">{{ t('My Orders') }}</h1>
      <p class="mt-1 text-sm text-ink-secondary">
        {{ t('Track payments, refunds, and per-seller shipment sub-orders.') }}
      </p>
    </div>

    <div v-if="isLoading" class="py-10 text-center text-sm text-ink-secondary">
      {{ t('Loading your orders...') }}
    </div>

    <div
      v-else-if="errorMessage"
      role="alert"
      class="rounded-control bg-status-danger-bg px-3 py-2 text-sm font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <BaseCard v-else-if="ordersPage?.totalCount === 0">
      <p class="py-6 text-center text-sm text-ink-secondary">
        {{ t('You have not placed any orders yet.') }}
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
                  {{ tLabel(ord.status) }}
                </BaseBadge>
              </div>
              <p class="mt-1 text-xs text-ink-muted">
                {{ ord.subOrders.length === 1 ? t('Split across 1 seller shipment') : t('Split across {count} seller shipments', { count: ord.subOrders.length }) }}
              </p>
            </div>

            <div class="text-right">
              <div class="text-lg font-bold text-brand-700">
                {{ formatSatangToThb(ord.totalSatang) }}
              </div>
              <span class="text-xs font-medium text-brand-600">{{ t('View Details →') }}</span>
            </div>
          </div>
        </BaseCard>
      </RouterLink>

      <BasePagination
        v-if="ordersPage"
        :page="ordersPage.page"
        :total-pages="ordersPage.totalPages"
        :total-count="ordersPage.totalCount"
        :item-label="t('orders')"
        @change="goToPage"
      />
    </div>
  </div>
</template>
