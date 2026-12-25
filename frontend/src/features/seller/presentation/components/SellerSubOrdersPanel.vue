<script setup lang="ts">
import { reactive, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BasePagination from '@/core/design-system/BasePagination.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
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
    errorMessage.value = err instanceof AppError ? err.message : 'Fulfillment update failed.'
  } finally {
    isBusy.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">
        Incoming Seller Sub-Orders ({{ subOrders.totalCount }})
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
      No customer sub-orders for your store yet.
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
              Ship to: {{ sub.shippingAddress.recipientName }} ({{ sub.shippingAddress.province }})
            </span>
          </div>
          <div class="flex items-center gap-2">
            <span class="font-bold text-brand-700">
              {{ formatSatangToThb(sub.subtotalSatang) }}
            </span>
            <BaseBadge variant="brand">{{ sub.fulfillmentStatus.replace('_', ' ') }}</BaseBadge>
          </div>
        </div>

        <ul class="mt-2 flex flex-col gap-1 text-xs text-ink-secondary">
          <li v-for="item in sub.items" :key="item.id">
            {{ item.productName }} (<code>{{ item.skuCode }}</code>) &times; {{ item.quantity }}
          </li>
        </ul>

        <div class="mt-3 flex flex-wrap items-center gap-2">
          <BaseButton
            v-if="sub.fulfillmentStatus === 'processing'"
            size="sm"
            :loading="isBusy"
            @click="advance(sub.id, 'packed')"
          >
            Mark Packed
          </BaseButton>

          <template v-else-if="sub.fulfillmentStatus === 'packed'">
            <input
              v-model="trackingInputs[sub.id]"
              type="text"
              placeholder="Tracking # (e.g. TH-KERRY-101)"
              class="rounded-control border border-line-strong bg-surface-card px-3 py-1.5 text-xs"
            />
            <BaseButton size="sm" :loading="isBusy" @click="advance(sub.id, 'shipped')">
              Dispatch Shipment
            </BaseButton>
          </template>

          <BaseButton
            v-else-if="sub.fulfillmentStatus === 'shipped'"
            variant="secondary"
            size="sm"
            :loading="isBusy"
            @click="advance(sub.id, 'delivered')"
          >
            Confirm Delivered
          </BaseButton>
        </div>
      </div>

      <BasePagination
        :page="subOrders.page"
        :total-pages="subOrders.totalPages"
        :total-count="subOrders.totalCount"
        item-label="sub-orders"
        :disabled="isBusy"
        @change="emit('changePage', $event)"
      />
    </div>
  </BaseCard>
</template>
