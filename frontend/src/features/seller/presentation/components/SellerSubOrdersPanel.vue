<script setup lang="ts">
import { reactive, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BasePagination from '@/core/design-system/BasePagination.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { formatDate, t, tLabel, tMessage } from '@/core/i18n'
import type {
  FulfillmentStatus,
  Page,
  SellerSubOrder,
} from '@/features/orders/domain/entities/order'

defineProps<{
  subOrders: Page<SellerSubOrder>
}>()

const emit = defineEmits<{
  updated: []
  changePage: [page: number]
}>()

const trackingInputs = reactive<Record<string, string>>({})
const errorMessage = ref<string | null>(null)
const isBusy = ref(false)

async function advance(
  subOrderId: string,
  target: Extract<FulfillmentStatus, 'packed' | 'shipped' | 'delivered'>,
): Promise<void> {
  isBusy.value = true
  errorMessage.value = null
  try {
    const { advanceSellerFulfillmentUseCase } = getContainer()
    await advanceSellerFulfillmentUseCase.execute(
      subOrderId,
      target,
      trackingInputs[subOrderId] ?? '',
    )
    emit('updated')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Fulfillment update failed.')
  } finally {
    isBusy.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">
        {{ t('Incoming Seller Sub-Orders ({totalCount})', { totalCount: subOrders.totalCount }) }}
      </h2>
    </template>

    <div
      v-if="errorMessage"
      role="alert"
      class="mb-4 rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <div v-if="subOrders.totalCount === 0"class="py-4 text-sm text-ink-secondary">
      {{ t('No customer sub-orders for your store yet.') }}
    </div>

    <div v-else class="flex flex-col gap-4">
      <div
        v-for="sub in subOrders.items"
        :key="sub.id"
        class="rounded-control border border-line-subtle bg-surface-muted p-4 text-sm"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <span class="font-mono font-bold text-ink-primary">{{ sub.orderNumber }}</span>
            <span class="ml-2 text-xs text-ink-secondary">
              {{ t('Ship to: {recipientName} ({province})', { recipientName: sub.shippingAddress.recipientName, province: sub.shippingAddress.province }) }}
            </span>
          </div>
          <div class="flex items-center gap-2">
            <span class="font-bold text-brand-700">
              {{ formatSatangToThb(sub.paidSatang) }}
            </span>
            <BaseBadge variant="brand">{{ tLabel(sub.fulfillmentStatus) }}</BaseBadge>
          </div>
        </div>

        <ul class="mt-2 flex flex-col gap-1 text-xs text-ink-secondary">
          <li v-for="item in sub.items" :key="item.id">
            {{ item.productName }} (<code>{{ item.skuCode }}</code>) &times; {{ item.quantity }}
          </li>
          <li v-if="sub.shippingFeeSatang > 0">
            {{ t('Includes {amount} shipping', { amount: formatSatangToThb(sub.shippingFeeSatang) }) }}
          </li>
          <li
            v-if="sub.fulfillmentStatus === 'processing' || sub.fulfillmentStatus === 'packed'"
            class="font-semibold text-status-warning-fg"
          >
            {{ t('Ship by {date}, or the buyer can cancel', { date: formatDate(sub.shipBy) }) }}
          </li>
        </ul>

        <div class="mt-3 flex flex-wrap items-center gap-2">
          <BaseButton
            v-if="sub.fulfillmentStatus === 'processing'"
            size="sm"
            :loading="isBusy"
            @click="advance(sub.id, 'packed')"
          >
            {{ t('Mark Packed') }}
          </BaseButton>

          <template v-else-if="sub.fulfillmentStatus === 'packed'">
            <input
              v-model="trackingInputs[sub.id]"
              type="text"
              :placeholder="t('Tracking # (e.g. TH-KERRY-101)')"
              class="rounded-control border border-line-strong bg-surface-card px-3 py-1.5 text-xs"
            />
            <BaseButton size="sm" :loading="isBusy" @click="advance(sub.id, 'shipped')">
              {{ t('Dispatch Shipment') }}
            </BaseButton>
          </template>

          <BaseButton
            v-else-if="sub.fulfillmentStatus === 'shipped'"
            variant="secondary"
            size="sm"
            :loading="isBusy"
            @click="advance(sub.id, 'delivered')"
          >
            {{ t('Confirm Delivered') }}
          </BaseButton>
        </div>
      </div>

      <BasePagination
        :page="subOrders.page"
        :total-pages="subOrders.totalPages"
        :total-count="subOrders.totalCount"
        :item-label="t('sub-orders')"
        :disabled="isBusy"
        @change="emit('changePage', $event)"
      />
    </div>
  </BaseCard>
</template>
