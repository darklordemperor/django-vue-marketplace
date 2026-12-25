<script setup lang="ts">
import { ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tLabel, tMessage } from '@/core/i18n'
import type { SellerWalletSummary } from '@/features/payouts/domain/entities/payout'

const props = defineProps<{
  wallet: SellerWalletSummary
  /** A suspended shop can look at its wallet but not withdraw. */
  canWithdraw: boolean
}>()

const emit = defineEmits<{
  updated: []
}>()

const amountThb = ref('')
const bankAccountLabel = ref('KBANK •••• 8842')
const isSubmitting = ref(false)
const feedback = ref<string | null>(null)
const errorMessage = ref<string | null>(null)

async function handleWithdraw(): Promise<void> {
  const thb = Number.parseFloat(amountThb.value)
  if (!Number.isFinite(thb) || thb <= 0) {
    errorMessage.value = t('Enter a valid withdrawal amount in THB.')
    return
  }
  isSubmitting.value = true
  errorMessage.value = null
  feedback.value = null
  try {
    const { payoutRepository } = getContainer()
    await payoutRepository.createPayoutRequest({
      amountSatang: Math.round(thb * 100),
      bankAccountLabel: bankAccountLabel.value.trim(),
    })
    amountThb.value = ''
    feedback.value = t('Payout withdrawal request submitted for Admin settlement.')
    emit('updated')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Unable to request payout.')
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-base font-bold text-ink-primary">
            {{ t('Seller Escrow Wallet & 5% Commission Ledger') }}
          </h2>
          <p class="text-xs text-ink-secondary">
            {{ t('Double-entry ledger credited on DELIVERED shipments (500 bps platform fee).') }}
          </p>
        </div>
        <BaseBadge variant="brand">{{ t('Available: {amount}', { amount: formatSatangToThb(props.wallet.availableBalanceSatang) }) }}</BaseBadge>
      </div>
    </template>

    <div class="grid grid-cols-2 gap-3 sm:grid-cols-5">
      <div class="rounded-control border border-line-subtle bg-surface-subtle p-3">
        <div class="text-xs text-ink-secondary">{{ t('Gross Earned') }}</div>
        <div class="mt-1 font-mono text-base font-bold tabular-nums text-ink-primary">
          {{ formatSatangToThb(props.wallet.grossEarnedSatang) }}
        </div>
      </div>
      <div class="rounded-control border border-line-subtle bg-surface-subtle p-3">
        <div class="text-xs text-ink-secondary">{{ t('Platform Fee (5%)') }}</div>
        <div class="mt-1 font-mono text-base font-bold tabular-nums text-status-danger-fg">
          -{{ formatSatangToThb(props.wallet.platformFeesSatang) }}
        </div>
      </div>
      <div class="rounded-control border border-line-subtle bg-surface-subtle p-3">
        <div class="text-xs text-ink-secondary">{{ t('On Hold') }}</div>
        <div class="mt-1 font-mono text-base font-bold tabular-nums text-ink-primary">
          {{ formatSatangToThb(props.wallet.heldSatang) }}
        </div>
      </div>
      <div class="rounded-control border border-line-subtle bg-surface-subtle p-3">
        <div class="text-xs text-ink-secondary">{{ t('Pending Payouts') }}</div>
        <div class="mt-1 font-mono text-base font-bold tabular-nums text-status-warning-fg">
          {{ formatSatangToThb(props.wallet.pendingPayoutSatang) }}
        </div>
      </div>
      <div class="rounded-control border border-line-subtle bg-surface-subtle p-3">
        <div class="text-xs text-ink-secondary">{{ t('Paid Out') }}</div>
        <div class="mt-1 font-mono text-base font-bold tabular-nums text-status-success-fg">
          {{ formatSatangToThb(props.wallet.paidOutSatang) }}
        </div>
      </div>
    </div>

    <p v-if="props.wallet.heldSatang > 0" class="mt-3 text-xs text-ink-secondary">
      {{ t('Money on hold becomes available when the buyer confirms the parcel, or 7 days after delivery if nobody reports a problem.') }}
    </p>

    <form
      v-if="props.canWithdraw"
      class="mt-4 grid grid-cols-1 items-end gap-3 border-t border-line-subtle pt-4 md:grid-cols-3"
      @submit.prevent="handleWithdraw"
    >
      <BaseInput
        id="wallet-withdraw-thb"
        v-model="amountThb"
        :label="t('Withdraw Amount (THB)')"
        placeholder="500.00"
      />
      <BaseInput
        id="wallet-bank-label"
        v-model="bankAccountLabel"
        :label="t('Bank Account Label')"
        placeholder="KBANK •••• 8842"
        required
      />
      <BaseButton
        type="submit"
        size="sm"
        :loading="isSubmitting"
        :disabled="props.wallet.availableBalanceSatang <= 0"
      >
        {{ t('Request Payout') }}
      </BaseButton>
    </form>

    <div
      v-if="errorMessage"
      role="alert"
      class="mt-3 rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>
    <div
      v-if="feedback"
      class="mt-3 rounded-control bg-status-success-bg px-3 py-2 text-xs font-medium text-status-success-fg"
    >
      {{ feedback }}
    </div>

    <div v-if="props.wallet.entries.length > 0" class="mt-4 border-t border-line-subtle pt-4">
      <h3 class="mb-2 text-xs font-bold uppercase tracking-wide text-ink-secondary">
        {{ t('Recent Double-Entry Ledger ({count})', { count: props.wallet.entries.length }) }}
      </h3>
      <ul class="divide-y divide-line-subtle text-xs">
        <li
          v-for="entry in props.wallet.entries.slice(0, 6)"
          :key="entry.id"
          class="flex flex-wrap items-center justify-between gap-2 py-2"
        >
          <div class="flex items-center gap-2">
            <BaseBadge :variant="entry.signedAmountSatang >= 0 ? 'success' : 'neutral'">
              {{ tLabel(entry.entryType) }}
            </BaseBadge>
            <span class="text-ink-primary">{{ tMessage(entry.description) }}</span>
          </div>
          <span
            class="font-mono font-bold tabular-nums"
            :class="entry.signedAmountSatang >= 0 ? 'text-status-success-fg' : 'text-status-danger-fg'"
          >
            {{ entry.signedAmountSatang >= 0 ? '+' : '-' }}{{ formatSatangToThb(Math.abs(entry.signedAmountSatang)) }}
          </span>
        </li>
      </ul>
    </div>
  </BaseCard>
</template>
