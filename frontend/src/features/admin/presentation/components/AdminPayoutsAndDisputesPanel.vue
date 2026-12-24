<script setup lang="ts">
import { ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import type { DisputeTicket } from '@/features/orders/domain/entities/order'
import type { PayoutRequest } from '@/features/payouts/domain/entities/payout'

const props = defineProps<{
  payoutRequests: readonly PayoutRequest[]
  disputes: readonly DisputeTicket[]
  canAct: boolean
}>()

const emit = defineEmits<{
  updated: []
}>()

const busyId = ref<string | null>(null)
const errorMessage = ref<string | null>(null)

async function reviewPayout(id: string, action: 'approve' | 'reject'): Promise<void> {
  busyId.value = id
  errorMessage.value = null
  try {
    const { payoutRepository } = getContainer()
    await payoutRepository.reviewPayoutRequest(
      id,
      action,
      action === 'approve' ? 'Settled via Admin Control Center' : 'Rejected by Admin',
    )
    emit('updated')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Payout review failed.'
  } finally {
    busyId.value = null
  }
}

async function resolveDispute(id: string, decision: 'approve_refund' | 'reject'): Promise<void> {
  busyId.value = id
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    await orderRepository.adminResolveDispute(
      id,
      decision,
      decision === 'approve_refund'
        ? 'Approved RMA refund, restocked SKU, and clawed back seller ledger.'
        : 'Dispute closed in favor of seller.',
    )
    emit('updated')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Dispute resolution failed.'
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
    <BaseCard>
      <template #header>
        <h2 class="text-base font-bold text-ink-primary">
          Seller Payout Approvals ({{ props.payoutRequests.length }})
        </h2>
      </template>

      <div
        v-if="errorMessage"
        role="alert"
        class="mb-3 rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
      >
        {{ errorMessage }}
      </div>

      <div v-if="props.payoutRequests.length === 0" class="py-4 text-sm text-ink-secondary">
        No seller payout requests yet.
      </div>

      <ul v-else class="divide-y divide-line-subtle text-sm">
        <li
          v-for="req in props.payoutRequests"
          :key="req.id"
          class="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-center"
        >
          <div>
            <div class="flex items-center gap-2">
              <span class="font-bold text-ink-primary">{{ req.storeName }}</span>
              <BaseBadge
                :variant="
                  req.status === 'paid'
                    ? 'success'
                    : req.status === 'pending'
                      ? 'warning'
                      : 'danger'
                "
              >
                {{ req.status }}
              </BaseBadge>
            </div>
            <div class="text-xs text-ink-secondary">
              <span class="font-mono font-bold text-brand-700">
                {{ formatSatangToThb(req.amountSatang) }}
              </span>
              • {{ req.bankAccountLabel }}
            </div>
          </div>

          <div v-if="props.canAct && req.status === 'pending'" class="flex gap-2">
            <BaseButton
              size="sm"
              :loading="busyId === req.id"
              @click="reviewPayout(req.id, 'approve')"
            >
              Approve &amp; Settle
            </BaseButton>
            <BaseButton
              variant="danger"
              size="sm"
              :loading="busyId === req.id"
              @click="reviewPayout(req.id, 'reject')"
            >
              Reject
            </BaseButton>
          </div>
        </li>
      </ul>
    </BaseCard>

    <BaseCard>
      <template #header>
        <h2 class="text-base font-bold text-ink-primary">
          RMA Dispute Mediation Queue ({{ props.disputes.length }})
        </h2>
      </template>

      <div v-if="props.disputes.length === 0" class="py-4 text-sm text-ink-secondary">
        No post-delivery RMA disputes awaiting review.
      </div>

      <ul v-else class="divide-y divide-line-subtle text-sm">
        <li v-for="d in props.disputes" :key="d.id" class="flex flex-col gap-2 py-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="font-mono font-bold text-ink-primary">
              {{ d.orderNumber }} • {{ d.storeName }}
            </span>
            <BaseBadge
              :variant="
                d.status === 'approved_refund'
                  ? 'danger'
                  : d.status === 'rejected'
                    ? 'neutral'
                    : 'warning'
              "
            >
              {{ d.status.replace('_', ' ') }}
            </BaseBadge>
          </div>
          <p class="text-xs text-ink-secondary">Buyer: {{ d.reason }}</p>
          <p v-if="d.sellerResponse" class="text-xs text-ink-primary">
            Seller: {{ d.sellerResponse }}
          </p>

          <div
            v-if="props.canAct && (d.status === 'open' || d.status === 'seller_responded')"
            class="mt-1 flex flex-wrap gap-2"
          >
            <BaseButton
              variant="danger"
              size="sm"
              :loading="busyId === d.id"
              @click="resolveDispute(d.id, 'approve_refund')"
            >
              Approve Refund &amp; Clawback
            </BaseButton>
            <BaseButton
              variant="secondary"
              size="sm"
              :loading="busyId === d.id"
              @click="resolveDispute(d.id, 'reject')"
            >
              Reject Dispute
            </BaseButton>
          </div>
        </li>
      </ul>
    </BaseCard>
  </div>
</template>
