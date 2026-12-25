<script setup lang="ts">
import { reactive, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tLabel, tMessage } from '@/core/i18n'
import type { DisputeTicket } from '@/features/orders/domain/entities/order'

const props = defineProps<{
  disputes: readonly DisputeTicket[]
}>()

const emit = defineEmits<{
  updated: []
}>()

const draftResponses = reactive<Record<string, string>>({})
const busyId = ref<string | null>(null)
const errorMessage = ref<string | null>(null)

async function handleRespond(disputeId: string): Promise<void> {
  const text = (draftResponses[disputeId] ?? '').trim()
  if (text.length < 5) {
    errorMessage.value = t('Response must be at least 5 characters.')
    return
  }
  busyId.value = disputeId
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    await orderRepository.sellerRespondDispute(disputeId, text)
    draftResponses[disputeId] = ''
    emit('updated')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to submit response.')
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">
        {{ t('Post-Delivery RMA Disputes ({count})', { count: props.disputes.length }) }}
      </h2>
    </template>

    <div
      v-if="errorMessage"
      role="alert"
      class="mb-3 rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <div v-if="props.disputes.length === 0" class="py-3 text-sm text-ink-secondary">
      {{ t('No RMA dispute tickets for your store.') }}
    </div>

    <ul v-else class="divide-y divide-line-subtle text-sm">
      <li v-for="d in props.disputes" :key="d.id" class="flex flex-col gap-2 py-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-mono font-bold text-ink-primary">{{ d.orderNumber }}</span>
          <BaseBadge
            :variant="
              d.status === 'approved_refund'
                ? 'danger'
                : d.status === 'rejected'
                  ? 'neutral'
                  : 'warning'
            "
          >
            {{ tLabel(d.status) }}
          </BaseBadge>
        </div>
        <p class="text-xs text-ink-secondary">{{ t('Buyer reason: {reason}', { reason: d.reason }) }}</p>
        <p v-if="d.sellerResponse" class="text-xs text-ink-primary">
          {{ t('Your response: {sellerResponse}', { sellerResponse: d.sellerResponse }) }}
        </p>

        <form
          v-if="d.status === 'open'"
          class="mt-1 flex flex-col gap-2 sm:flex-row sm:items-end"
          @submit.prevent="handleRespond(d.id)"
        >
          <div class="flex-1">
            <BaseInput
              :id="`seller-dispute-${d.id}`"
              :model-value="draftResponses[d.id] ?? ''"
              :label="t('Seller Response')"
              :placeholder="t('Explain packaging proof or approve return...')"
              @update:model-value="(val: string) => (draftResponses[d.id] = val)"
            />
          </div>
          <BaseButton type="submit" size="sm" :loading="busyId === d.id">
            {{ t('Submit Response') }}
          </BaseButton>
        </form>
      </li>
    </ul>
  </BaseCard>
</template>
