<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import BaseModal from '@/core/design-system/BaseModal.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import type {
  DisputeTicket,
  MockPaymentOutcome,
  OrderDetail,
  PaymentProvider,
  PaymentTransaction,
  SellerSubOrder,
} from '../../domain/entities/order'

const route = useRoute()
const router = useRouter()

const order = ref<OrderDetail | null>(null)
const payments = ref<readonly PaymentTransaction[]>([])
const paymentProvider = ref<PaymentProvider | null>(null)
const noticeMessage = ref<string | null>(null)
const disputes = ref<readonly DisputeTicket[]>([])
const cancelTargetSub = ref<SellerSubOrder | null>(null)
const disputeTargetSub = ref<SellerSubOrder | null>(null)
const disputeReason = ref('')
const disputeEvidenceUrl = ref('')
const isLoading = ref(true)
const isActing = ref(false)
const errorMessage = ref<string | null>(null)

function getDisputeForSubOrder(subOrderId: string): DisputeTicket | undefined {
  return disputes.value.find((d) => d.subOrderId === subOrderId)
}

const canRefund = computed(() => {
  if (!order.value || order.value.status !== 'paid') return false
  return order.value.subOrders.every(
    (s) => s.fulfillmentStatus !== 'shipped' && s.fulfillmentStatus !== 'delivered',
  )
})

function canCancelSubOrder(sub: SellerSubOrder): boolean {
  return sub.fulfillmentStatus === 'awaiting_payment' || sub.fulfillmentStatus === 'processing'
}

async function reloadOrder(): Promise<void> {
  const orderId = String(route.params.id ?? '')
  const { orderRepository } = getContainer()
  const [ord, txs, buyerDisputes] = await Promise.all([
    orderRepository.getBuyerOrder(orderId),
    orderRepository.listOrderPayments(orderId),
    orderRepository.listBuyerDisputes().catch(() => []),
  ])
  order.value = ord
  payments.value = txs
  disputes.value = buyerDisputes
}

async function submitDispute(): Promise<void> {
  if (!order.value || !disputeTargetSub.value || disputeReason.value.trim().length < 5) return
  isActing.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    await orderRepository.openDispute({
      orderId: order.value.id,
      subOrderId: disputeTargetSub.value.id,
      reason: disputeReason.value.trim(),
      evidenceUrl: disputeEvidenceUrl.value.trim(),
    })
    disputeTargetSub.value = null
    disputeReason.value = ''
    disputeEvidenceUrl.value = ''
    await reloadOrder()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Unable to open dispute.'
  } finally {
    isActing.value = false
  }
}

async function handleMockPayment(outcome: MockPaymentOutcome): Promise<void> {
  if (!order.value) return
  isActing.value = true
  errorMessage.value = null
  try {
    const { processPaymentUseCase } = getContainer()
    await processPaymentUseCase.execute({
      orderId: order.value.id,
      idempotencyKey: `pay-${crypto.randomUUID()}`,
      simulateOutcome: outcome,
    })
    await reloadOrder()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Payment simulation failed.'
  } finally {
    isActing.value = false
  }
}

async function handleGoToCheckout(): Promise<void> {
  if (!order.value) return
  isActing.value = true
  errorMessage.value = null
  try {
    window.location.assign(await getContainer().orderRepository.startCheckout(order.value.id))
  } catch (err) {
    errorMessage.value =
      err instanceof AppError ? err.message : 'Unable to open the payment page.'
    isActing.value = false
  }
}

/** Runs when the buyer comes back from the payment provider's page. */
async function confirmReturnFromCheckout(): Promise<void> {
  const checkoutId = route.query.checkout_id
  if (typeof checkoutId !== 'string') return
  try {
    await getContainer().orderRepository.confirmCheckout(checkoutId)
    await reloadOrder()
    if (order.value?.status === 'pending_payment') {
      noticeMessage.value = 'Your payment is still being processed. Refresh this page in a moment.'
    }
    await router.replace({ query: {} })
  } catch (err) {
    errorMessage.value =
      err instanceof AppError
        ? err.message
        : 'We could not check your payment yet. Refresh this page in a moment.'
  }
}

async function handleCancelUnpaid(): Promise<void> {
  if (!order.value) return
  isActing.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    order.value = await orderRepository.cancelUnpaidOrder(order.value.id)
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Unable to cancel order.'
  } finally {
    isActing.value = false
  }
}

async function confirmCancelSubOrder(): Promise<void> {
  if (!order.value || !cancelTargetSub.value) return
  isActing.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    await orderRepository.cancelSubOrder(order.value.id, cancelTargetSub.value.id)
    cancelTargetSub.value = null
    await reloadOrder()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Unable to cancel shipment.'
  } finally {
    isActing.value = false
  }
}

async function handleRefund(): Promise<void> {
  if (!order.value) return
  isActing.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    await orderRepository.refundOrderPayment(order.value.id)
    await reloadOrder()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Refund failed.'
  } finally {
    isActing.value = false
  }
}

onMounted(async () => {
  isLoading.value = true
  try {
    await reloadOrder()
    if (order.value?.status === 'pending_payment') {
      paymentProvider.value = await getContainer().orderRepository.getPaymentProvider()
    }
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Order not found.'
  } finally {
    isLoading.value = false
  }
  await confirmReturnFromCheckout()
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <RouterLink to="/orders" class="text-sm font-medium text-brand-600 hover:text-brand-700">
        &larr; Back to My Orders
      </RouterLink>
    </div>

    <div v-if="isLoading" class="py-10 text-center text-sm text-ink-secondary">
      Loading order details...
    </div>

    <div
      v-if="errorMessage"
      role="alert"
      class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <div
      v-if="noticeMessage"
      role="status"
      class="rounded-control bg-status-warning-bg px-4 py-3 text-sm font-medium text-status-warning-fg"
    >
      {{ noticeMessage }}
    </div>

    <template v-if="order">
      <BaseCard>
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div class="flex flex-wrap items-center gap-2.5">
              <h1 class="font-mono text-xl font-bold text-ink-primary">
                {{ order.orderNumber }}
              </h1>
              <BaseBadge
                :variant="
                  order.status === 'paid'
                    ? 'success'
                    : order.status === 'pending_payment'
                      ? 'warning'
                      : 'neutral'
                "
              >
                {{ order.status.replace('_', ' ') }}
              </BaseBadge>
              <BaseBadge v-if="order.couponCode" variant="brand">
                Coupon: {{ order.couponCode }} (-{{ formatSatangToThb(order.discountSatang) }})
              </BaseBadge>
            </div>
            <p class="mt-1 text-xs text-ink-secondary">
              Ship to: {{ order.shippingAddress.recipientName }} ({{ order.shippingAddress.phone }})
              — {{ order.shippingAddress.addressLine }}, {{ order.shippingAddress.province }}
              {{ order.shippingAddress.postalCode }}
            </p>
          </div>

          <div class="font-mono text-2xl font-bold tabular-nums text-brand-700">
            {{ formatSatangToThb(order.totalSatang) }}
          </div>
        </div>

        <div
          v-if="order.status === 'pending_payment'"
          class="mt-5 flex flex-wrap items-center gap-3 border-t border-line-subtle pt-4"
        >
          <BaseButton
            v-if="paymentProvider === 'stripe'"
            :loading="isActing"
            @click="handleGoToCheckout"
          >
            Pay by Card
          </BaseButton>
          <template v-else-if="paymentProvider === 'mock_gateway'">
            <BaseButton :loading="isActing" @click="handleMockPayment('succeed')">
              Pay Now (Mock Succeed &amp; Commit Stock)
            </BaseButton>
            <BaseButton
              variant="secondary"
              :loading="isActing"
              @click="handleMockPayment('fail')"
            >
              Simulate Card Decline
            </BaseButton>
          </template>
          <BaseButton variant="danger" :loading="isActing" @click="handleCancelUnpaid">
            Cancel Full Order
          </BaseButton>
        </div>

        <div
          v-else-if="canRefund"
          class="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-line-subtle pt-4"
        >
          <span class="text-xs text-ink-secondary">
            Order is paid and not yet delivered — eligible for full or per-vendor partial refund.
          </span>
          <BaseButton variant="danger" size="sm" :loading="isActing" @click="handleRefund">
            Refund Full Order &amp; Restock
          </BaseButton>
        </div>
      </BaseCard>

      <div class="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div class="flex flex-col gap-4 lg:col-span-2">
          <h2 class="text-base font-bold text-ink-primary">
            Per-Seller Shipments ({{ order.subOrders.length }})
          </h2>

          <BaseCard v-for="sub in order.subOrders" :key="sub.id">
            <template #header>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-bold text-ink-primary">Store: {{ sub.storeName }}</span>
                  <span v-if="sub.discountSatang > 0" class="text-xs font-medium text-status-success-fg">
                    (-{{ formatSatangToThb(sub.discountSatang) }} discount)
                  </span>
                </div>
                <div class="flex flex-wrap items-center gap-2">
                  <span v-if="sub.trackingNumber" class="font-mono text-xs text-brand-700">
                    Tracking: {{ sub.trackingNumber }}
                  </span>
                  <BaseBadge
                    :variant="
                      sub.fulfillmentStatus === 'delivered'
                        ? 'success'
                        : sub.fulfillmentStatus === 'cancelled' || sub.fulfillmentStatus === 'refunded'
                          ? 'danger'
                          : 'brand'
                    "
                  >
                    {{ sub.fulfillmentStatus.replace('_', ' ') }}
                  </BaseBadge>
                  <BaseButton
                    v-if="canCancelSubOrder(sub)"
                    variant="ghost"
                    size="sm"
                    :disabled="isActing"
                    @click="cancelTargetSub = sub"
                  >
                    Cancel Store Items
                  </BaseButton>
                  <BaseButton
                    v-if="sub.fulfillmentStatus === 'delivered' && !getDisputeForSubOrder(sub.id)"
                    variant="secondary"
                    size="sm"
                    :disabled="isActing"
                    @click="disputeTargetSub = sub"
                  >
                    Request Return / Dispute
                  </BaseButton>
                  <BaseBadge
                    v-else-if="getDisputeForSubOrder(sub.id)"
                    variant="warning"
                  >
                    RMA: {{ getDisputeForSubOrder(sub.id)?.status.replace('_', ' ') }}
                  </BaseBadge>
                </div>
              </div>
            </template>

            <ul class="divide-y divide-line-subtle text-sm">
              <li
                v-for="item in sub.items"
                :key="item.id"
                class="flex items-center justify-between py-2.5"
              >
                <div>
                  <div class="font-semibold text-ink-primary">{{ item.productName }}</div>
                  <div class="text-xs text-ink-muted">
                    <code>{{ item.skuCode }}</code> &times; {{ item.quantity }} @
                    {{ formatSatangToThb(item.unitPriceSatang) }}
                  </div>
                </div>
                <span class="font-mono font-bold tabular-nums text-ink-primary">
                  {{ formatSatangToThb(item.lineTotalSatang) }}
                </span>
              </li>
            </ul>
          </BaseCard>
        </div>

        <div>
          <BaseCard>
            <template #header>
              <h2 class="text-base font-bold text-ink-primary">Payment Transactions</h2>
            </template>

            <div v-if="payments.length === 0" class="py-4 text-xs text-ink-secondary">
              No payment attempts recorded yet.
            </div>

            <ul v-else class="divide-y divide-line-subtle text-xs">
              <li v-for="tx in payments" :key="tx.id" class="flex flex-col gap-1 py-2.5">
                <div class="flex items-center justify-between">
                  <span class="font-mono font-bold">{{ tx.providerReference }}</span>
                  <BaseBadge
                    :variant="
                      tx.status === 'succeeded'
                        ? 'success'
                        : tx.status === 'refunded'
                          ? 'brand'
                          : 'danger'
                    "
                  >
                    {{ tx.status }}
                  </BaseBadge>
                </div>
                <div class="text-ink-secondary">
                  {{ formatSatangToThb(tx.amountSatang) }}
                  <span v-if="tx.failureReason" class="text-status-danger-fg">
                    — {{ tx.failureReason }}
                  </span>
                </div>
              </li>
            </ul>
          </BaseCard>
        </div>
      </div>
    </template>

    <BaseModal
      :open="cancelTargetSub !== null"
      title="Cancel Store Shipment?"
      @close="cancelTargetSub = null"
    >
      <div v-if="cancelTargetSub" class="flex flex-col gap-4 text-sm text-ink-secondary">
        <p>
          Cancel items from <strong class="text-ink-primary">{{ cancelTargetSub.storeName }}</strong>?
          <template v-if="cancelTargetSub.fulfillmentStatus === 'processing'">
            Stock will be restocked and an idempotent partial refund of
            <strong class="font-mono text-ink-primary">
              {{ formatSatangToThb(Math.max(1, cancelTargetSub.subtotalSatang - cancelTargetSub.discountSatang)) }}
            </strong>
            will be recorded while other stores continue shipping.
          </template>
          <template v-else>
            Reserved SKU stock for this store will be released immediately.
          </template>
        </p>
        <div class="flex justify-end gap-2">
          <BaseButton variant="secondary" size="sm" @click="cancelTargetSub = null">
            Keep Shipment
          </BaseButton>
          <BaseButton variant="danger" size="sm" :loading="isActing" @click="confirmCancelSubOrder">
            Confirm Cancel
          </BaseButton>
        </div>
      </div>
    </BaseModal>

    <BaseModal
      :open="disputeTargetSub !== null"
      title="Open Post-Delivery RMA / Dispute"
      @close="disputeTargetSub = null"
    >
      <form v-if="disputeTargetSub" class="flex flex-col gap-3" @submit.prevent="submitDispute">
        <p class="text-xs text-ink-secondary">
          Store: <strong class="text-ink-primary">{{ disputeTargetSub.storeName }}</strong>. Describe
          the item defect or missing piece for Seller response &amp; Admin mediation.
        </p>
        <BaseInput
          id="buyer-dispute-reason"
          v-model="disputeReason"
          label="Dispute Reason"
          placeholder="Item arrived damaged or missing accessories..."
          required
        />
        <BaseInput
          id="buyer-dispute-evidence"
          v-model="disputeEvidenceUrl"
          label="Evidence URL (optional)"
          placeholder="https://..."
        />
        <div class="flex justify-end gap-2 pt-2">
          <BaseButton variant="secondary" size="sm" @click="disputeTargetSub = null">
            Cancel
          </BaseButton>
          <BaseButton type="submit" size="sm" :loading="isActing">Submit RMA Ticket</BaseButton>
        </div>
      </form>
    </BaseModal>
  </div>
</template>
