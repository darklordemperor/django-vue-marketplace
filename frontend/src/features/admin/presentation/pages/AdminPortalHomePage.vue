<script setup lang="ts">
import { onMounted, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import BaseSelect from '@/core/design-system/BaseSelect.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tLabel, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { Category } from '@/features/catalog/domain/entities/catalog'
import type {
  Coupon,
  CouponDiscountType,
  DisputeTicket,
  ExpiredOrdersSweepResult,
  PlatformAdminAnalytics,
} from '@/features/orders/domain/entities/order'
import type { PayoutRequest } from '@/features/payouts/domain/entities/payout'
import type { VendorStore } from '@/features/vendors/domain/entities/vendor'
import AdminAnalyticsPanel from '../components/AdminAnalyticsPanel.vue'
import AdminHistoryPanel from '../components/AdminHistoryPanel.vue'
import AdminOverviewSkeleton from '../components/AdminOverviewSkeleton.vue'
import AdminPayoutsAndDisputesPanel from '../components/AdminPayoutsAndDisputesPanel.vue'

const authStore = useAuthStore()

const stores = ref<readonly VendorStore[]>([])
const categories = ref<readonly Category[]>([])
const coupons = ref<readonly Coupon[]>([])
const payoutRequests = ref<readonly PayoutRequest[]>([])
const disputes = ref<readonly DisputeTicket[]>([])
const analytics = ref<PlatformAdminAnalytics | null>(null)
const lastSweep = ref<ExpiredOrdersSweepResult | null>(null)
const categoryName = ref('')
const categoryDesc = ref('')
const couponCode = ref('')
const couponType = ref<string>('percentage')
const couponValue = ref('10')
const errorMessage = ref<string | null>(null)
const isLoading = ref(true)
const isWorking = ref(false)
const isSweeping = ref(false)
const historyPanel = ref<InstanceType<typeof AdminHistoryPanel> | null>(null)

async function refreshData(): Promise<void> {
  const { vendorRepository, catalogRepository, orderRepository, payoutRepository } = getContainer()
  const [
    loadedStores,
    loadedCategories,
    loadedAnalytics,
    loadedCoupons,
    loadedPayouts,
    loadedDisputes,
  ] = await Promise.all([
    vendorRepository.listAdminStores(),
    catalogRepository.listCategories(),
    orderRepository.getPlatformAdminAnalytics(),
    authStore.userRole === 'admin'
      ? orderRepository.listAdminCoupons().catch(() => [])
      : Promise.resolve([]),
    authStore.userRole === 'admin'
      ? payoutRepository.listAdminPayoutRequests().catch(() => [])
      : Promise.resolve([]),
    orderRepository.listAdminDisputes().catch(() => []),
  ])
  stores.value = loadedStores
  categories.value = loadedCategories
  analytics.value = loadedAnalytics
  coupons.value = loadedCoupons
  payoutRequests.value = loadedPayouts
  disputes.value = loadedDisputes
  void historyPanel.value?.load()
}

async function handleCreateCoupon(): Promise<void> {
  if (!couponCode.value.trim()) return
  isWorking.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    const rawNum = Math.max(1, Number.parseInt(couponValue.value, 10) || 10)
    const discountValue = couponType.value === 'fixed_satang' ? rawNum * 100 : rawNum
    await orderRepository.createAdminCoupon({
      code: couponCode.value.trim().toUpperCase(),
      discountType: couponType.value as CouponDiscountType,
      discountValue,
      maxUses: 100,
    })
    couponCode.value = ''
    await refreshData()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to create coupon.')
  } finally {
    isWorking.value = false
  }
}

async function handleSweepExpired(): Promise<void> {
  isSweeping.value = true
  errorMessage.value = null
  try {
    const { orderRepository } = getContainer()
    lastSweep.value = await orderRepository.sweepExpiredOrders()
    await refreshData()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Expiry sweep failed.')
  } finally {
    isSweeping.value = false
  }
}

async function handleCreateCategory(): Promise<void> {
  if (!categoryName.value.trim()) return
  isWorking.value = true
  errorMessage.value = null
  try {
    const { createCategoryUseCase } = getContainer()
    await createCategoryUseCase.execute({
      name: categoryName.value,
      description: categoryDesc.value,
    })
    categoryName.value = ''
    categoryDesc.value = ''
    await refreshData()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Failed to create category.')
  } finally {
    isWorking.value = false
  }
}

async function handleApprove(storeId: string): Promise<void> {
  isWorking.value = true
  errorMessage.value = null
  try {
    const { reviewVendorStoreUseCase } = getContainer()
    await reviewVendorStoreUseCase.execute(storeId, 'approve')
    await refreshData()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Approval failed.')
  } finally {
    isWorking.value = false
  }
}

async function handleSuspend(storeId: string): Promise<void> {
  isWorking.value = true
  errorMessage.value = null
  try {
    const { reviewVendorStoreUseCase } = getContainer()
    await reviewVendorStoreUseCase.execute(storeId, 'suspend', 'Suspended by platform moderator')
    await refreshData()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Suspension failed.')
  } finally {
    isWorking.value = false
  }
}

onMounted(async () => {
  try {
    await refreshData()
  } finally {
    isLoading.value = false
  }
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-2xl font-bold text-ink-primary">{{ t('Platform Control Center') }}</h1>
      <p class="mt-1 text-sm text-ink-secondary">
        {{ t('Monitor PostgreSQL 18 GMV analytics, sweep expired unpaid reservations, approve seller stores, and manage catalog categories.') }}
      </p>
    </div>

    <div
      v-if="errorMessage"
      role="alert"
      class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
    </div>

    <AdminOverviewSkeleton v-if="isLoading" />

    <template v-else>
      <AdminAnalyticsPanel
        v-if="analytics"
        :analytics="analytics"
        :last-sweep="lastSweep"
        :sweeping="isSweeping"
        :can-trigger-sweep="authStore.userRole === 'admin'"
        @sweep="handleSweepExpired"
      />

      <AdminPayoutsAndDisputesPanel
        :payout-requests="payoutRequests"
        :disputes="disputes"
        :can-act="authStore.userRole === 'admin'"
        @updated="refreshData"
      />
    </template>

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <BaseCard>
        <template #header>
          <h2 class="text-base font-bold text-ink-primary">
            {{ t('Marketplace Categories (Redis Cached)') }}
          </h2>
        </template>

        <form
          v-if="authStore.userRole === 'admin'"
          class="flex flex-col gap-3"
          @submit.prevent="handleCreateCategory"
        >
          <BaseInput
            id="admin-cat-name"
            v-model="categoryName"
            :label="t('New category name')"
            :placeholder="t('Audio & Electronics')"
            required
          />
          <BaseInput
            id="admin-cat-desc"
            v-model="categoryDesc"
            :label="t('Description')"
            :placeholder="t('Headphones, speakers, DACs...')"
          />
          <BaseButton type="submit" size="sm" :loading="isWorking">{{ t('Add Category') }}</BaseButton>
        </form>

        <SkeletonRows v-if="isLoading" class="mt-5" />

        <ul v-else class="mt-5 divide-y divide-line-subtle text-sm">
          <li
            v-for="cat in categories"
            :key="cat.id"
            class="flex items-center justify-between py-2.5"
          >
            <span class="font-medium text-ink-primary">{{ cat.name }}</span>
            <code class="text-xs text-ink-muted">{{ cat.slug }}</code>
          </li>
        </ul>
      </BaseCard>

      <BaseCard>
        <template #header>
          <h2 class="text-base font-bold text-ink-primary">{{ t('Vendor Store Applications') }}</h2>
        </template>

        <SkeletonRows v-if="isLoading" />

        <div v-else-if="stores.length === 0" class="py-6 text-sm text-ink-secondary">
          {{ t('No vendor applications submitted yet.') }}
        </div>

        <ul v-else class="divide-y divide-line-subtle">
          <li
            v-for="store in stores"
            :key="store.id"
            class="flex flex-col justify-between gap-3 py-3.5 sm:flex-row sm:items-center"
          >
            <div>
              <div class="flex items-center gap-2">
                <span class="font-semibold text-ink-primary">{{ store.storeName }}</span>
                <BaseBadge
                  :variant="
                    store.status === 'approved'
                      ? 'success'
                      : store.status === 'pending'
                        ? 'warning'
                        : 'danger'
                  "
                >
                  {{ tLabel(store.status) }}
                </BaseBadge>
              </div>
              <span class="text-xs text-ink-muted">{{ t('slug: {slug}', { slug: store.slug }) }}</span>
            </div>

            <div v-if="authStore.userRole === 'admin'" class="flex gap-2">
              <BaseButton
                v-if="store.status !== 'approved'"
                size="sm"
                :loading="isWorking"
                @click="handleApprove(store.id)"
              >
                {{ t('Approve') }}
              </BaseButton>
              <BaseButton
                v-if="store.status === 'approved'"
                variant="danger"
                size="sm"
                :loading="isWorking"
                @click="handleSuspend(store.id)"
              >
                {{ t('Suspend') }}
              </BaseButton>
            </div>
          </li>
        </ul>
      </BaseCard>
    </div>

    <BaseCard v-if="authStore.userRole === 'admin'">
      <template #header>
        <h2 class="text-base font-bold text-ink-primary">
          {{ t('Multi-Vendor Promo Codes (Exact Satang Allocation)') }}
        </h2>
      </template>

      <form class="grid grid-cols-1 items-end gap-3 md:grid-cols-4" @submit.prevent="handleCreateCoupon">
        <BaseInput
          id="admin-coupon-code"
          v-model="couponCode"
          :label="t('Coupon Code')"
          placeholder="WELCOME10"
          required
        />
        <BaseSelect
          id="admin-coupon-type"
          v-model="couponType"
          :label="t('Discount Type')"
          :options="[
            { value: 'percentage', label: t('Percentage (%)') },
            { value: 'fixed_satang', label: t('Fixed Amount (THB)') },
          ]"
        />
        <BaseInput
          id="admin-coupon-val"
          v-model="couponValue"
          :label="t('Value (% or THB)')"
          placeholder="10"
          required
        />
        <BaseButton type="submit" size="sm" :loading="isWorking">{{ t('Create Coupon') }}</BaseButton>
      </form>

      <SkeletonRows v-if="isLoading" :rows="2" class="mt-4" />

      <ul v-else-if="coupons.length > 0" class="mt-4 divide-y divide-line-subtle text-sm">
        <li
          v-for="c in coupons"
          :key="c.id"
          class="flex flex-wrap items-center justify-between gap-2 py-2.5"
        >
          <div class="flex items-center gap-2">
            <span class="font-mono font-bold text-brand-700">{{ c.code }}</span>
            <BaseBadge variant="neutral">
              {{
                c.discountType === 'percentage'
                  ? t('{discount} OFF', { discount: `${c.discountValue}%` })
                  : t('{discount} OFF', { discount: formatSatangToThb(c.discountValue) })
              }}
            </BaseBadge>
          </div>
          <span class="font-mono text-xs text-ink-secondary">
            {{ t('Used {usedCount} / {maxUses}', { usedCount: c.usedCount, maxUses: c.maxUses }) }}
          </span>
        </li>
      </ul>
    </BaseCard>

    <AdminHistoryPanel v-if="authStore.userRole === 'admin'" ref="historyPanel" />
  </div>
</template>
