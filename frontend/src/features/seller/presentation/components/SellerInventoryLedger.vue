<script setup lang="ts">
import { ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tLabel, tMessage } from '@/core/i18n'
import type { StockItem, StockMovement } from '@/features/inventory/domain/entities/inventory'

defineProps<{
  items: readonly StockItem[]
}>()

const emit = defineEmits<{
  adjusted: []
}>()

const activeSkuId = ref<string | null>(null)
const deltaInput = ref('10')
const reasonInput = ref('Restock from warehouse')
const movements = ref<readonly StockMovement[]>([])
const errorMessage = ref<string | null>(null)
const isLoadingMovements = ref(false)
const isBusy = ref(false)

async function openLedger(skuId: string): Promise<void> {
  activeSkuId.value = skuId
  errorMessage.value = null
  movements.value = []
  isLoadingMovements.value = true
  try {
    const loaded = await getContainer().inventoryRepository.listSkuMovements(skuId)
    if (activeSkuId.value === skuId) movements.value = loaded
  } finally {
    if (activeSkuId.value === skuId) isLoadingMovements.value = false
  }
}

async function submitAdjustment(): Promise<void> {
  if (!activeSkuId.value) return
  isBusy.value = true
  errorMessage.value = null
  try {
    const delta = Number.parseInt(deltaInput.value, 10)
    const { adjustSellerStockUseCase, inventoryRepository } = getContainer()
    await adjustSellerStockUseCase.execute(activeSkuId.value, delta, reasonInput.value)
    movements.value = await inventoryRepository.listSkuMovements(activeSkuId.value)
    emit('adjusted')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Stock adjustment failed.')
  } finally {
    isBusy.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">
        {{ t('Inventory Balances & Immutable Movement Ledger') }}
      </h2>
    </template>

    <div v-if="items.length === 0" class="py-4 text-sm text-ink-secondary">
      {{ t('No SKU stock items provisioned yet. Create a product above to initialize stock.') }}
    </div>

    <div v-else class="overflow-x-auto">
      <table class="w-full text-left text-sm">
        <thead class="border-b border-line-subtle text-xs text-ink-muted uppercase">
          <tr>
            <th class="py-2.5 pr-4">{{ t('SKU Code') }}</th>
            <th class="py-2.5 pr-4">{{ t('Product') }}</th>
            <th class="py-2.5 pr-4">{{ t('Available') }}</th>
            <th class="py-2.5 pr-4">{{ t('Reserved') }}</th>
            <th class="py-2.5">{{ t('Actions') }}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line-subtle">
          <tr v-for="item in items" :key="item.id">
            <td class="py-3 pr-4 font-mono text-xs font-bold">{{ item.skuCode }}</td>
            <td class="py-3 pr-4 text-ink-primary">{{ item.productName }}</td>
            <td class="py-3 pr-4">
              <BaseBadge :variant="item.availableQty > 0 ? 'success' : 'danger'">
                {{ item.availableQty }}
              </BaseBadge>
            </td>
            <td class="py-3 pr-4 text-ink-secondary">{{ item.reservedQty }}</td>
            <td class="py-3">
              <BaseButton variant="secondary" size="sm" @click="openLedger(item.skuId)">
                {{ t('Adjust / Ledger') }}
              </BaseButton>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div
      v-if="activeSkuId"
      class="mt-6 rounded-control border border-line-subtle bg-surface-muted p-4"
    >
      <h3 class="text-sm font-bold text-ink-primary">{{ t('Row-Locked Stock Adjustment & Audit Log') }}</h3>

      <div
        v-if="errorMessage"
        role="alert"
        class="mt-2 rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
      >
        {{ errorMessage }}
      </div>

      <form
        class="mt-3 grid grid-cols-1 items-end gap-3 md:grid-cols-3"
        @submit.prevent="submitAdjustment"
      >
        <BaseInput
          id="adj-delta"
          v-model="deltaInput"
          :label="t('Delta Qty (+restock / -deduct)')"
          required
        />
        <BaseInput id="adj-reason" v-model="reasonInput" :label="t('Audit Reason')" required />
        <BaseButton type="submit" size="sm" :loading="isBusy">{{ t('Apply Atomic Adjustment') }}</BaseButton>
      </form>

      <SkeletonRegion v-if="isLoadingMovements" :label="t('Loading stock history...')" class="mt-4">
        <SkeletonRows :rows="3" />
      </SkeletonRegion>

      <ul v-else class="mt-4 divide-y divide-line-subtle text-xs">
        <li
          v-for="mv in movements"
          :key="mv.id"
          class="flex items-center justify-between py-2"
        >
          <div>
            <BaseBadge variant="neutral">{{ tLabel(mv.movementType) }}</BaseBadge>
            <span class="ml-2 text-ink-primary">{{ tMessage(mv.reason) }}</span>
          </div>
          <span class="font-mono font-semibold">
            {{ t('{deltaQty} → bal {balanceAfter}', { deltaQty: mv.deltaQty > 0 ? `+${mv.deltaQty}` : mv.deltaQty, balanceAfter: mv.balanceAfter }) }}
          </span>
        </li>
      </ul>
    </div>
  </BaseCard>
</template>
