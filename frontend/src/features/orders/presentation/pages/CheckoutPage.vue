<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import type { SavedShippingAddress } from '@/features/auth/domain/entities/address'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import type { CouponPreview } from '../../domain/entities/order'
import CheckoutSkeleton from '../components/CheckoutSkeleton.vue'

const authStore = useAuthStore()
const cartStore = useCartStore()
const router = useRouter()

const savedAddresses = ref<readonly SavedShippingAddress[]>([])
const selectedAddressId = ref<string | null>(null)
const saveAddressToBook = ref(true)
const addressLabel = ref('Home')

const recipientName = ref(authStore.currentUser?.fullName ?? '')
const phone = ref('0891234567')
const addressLine = ref('')
const province = ref('Bangkok')
const postalCode = ref('10110')
const idempotencyKey = ref(`chk-${crypto.randomUUID()}`)

const couponInput = ref('')
const appliedPreview = ref<CouponPreview | null>(null)
const couponError = ref<string | null>(null)
const isCheckingCoupon = ref(false)

const isPreparing = ref(true)
const isSubmitting = ref(false)
const errorMessage = ref<string | null>(null)

const payableTotalSatang = computed(() =>
  appliedPreview.value ? appliedPreview.value.finalTotalSatang : cartStore.totalSatang,
)

function applySavedAddress(addr: SavedShippingAddress): void {
  selectedAddressId.value = addr.id
  recipientName.value = addr.recipientName
  phone.value = addr.phone
  addressLine.value = addr.addressLine
  province.value = addr.province
  postalCode.value = addr.postalCode
  saveAddressToBook.value = false
}

async function handleApplyCoupon(): Promise<void> {
  if (!couponInput.value.trim()) {
    appliedPreview.value = null
    couponError.value = null
    return
  }
  isCheckingCoupon.value = true
  couponError.value = null
  try {
    const { orderRepository } = getContainer()
    appliedPreview.value = await orderRepository.previewCoupon(couponInput.value.trim())
  } catch (err) {
    appliedPreview.value = null
    couponError.value = err instanceof AppError ? tMessage(err.message) : t('Invalid coupon code.')
  } finally {
    isCheckingCoupon.value = false
  }
}

function clearCoupon(): void {
  couponInput.value = ''
  appliedPreview.value = null
  couponError.value = null
}

onMounted(async () => {
  await cartStore.loadCart()
  if (cartStore.totalItems === 0) {
    await router.replace('/cart')
    return
  }
  try {
    const { addressRepository } = getContainer()
    const list = await addressRepository.listAddresses()
    savedAddresses.value = list
    const defaultAddr = list.find((a) => a.isDefault) ?? list[0]
    if (defaultAddr) {
      applySavedAddress(defaultAddr)
    }
  } catch {
    // Allow manual shipping address entry if address book is empty
  } finally {
    isPreparing.value = false
  }
})

async function handlePlaceOrder(): Promise<void> {
  isSubmitting.value = true
  errorMessage.value = null
  try {
    const { placeOrderUseCase, addressRepository } = getContainer()
    if (saveAddressToBook.value && !selectedAddressId.value) {
      await addressRepository
        .createAddress({
          label: addressLabel.value.trim() || 'Home',
          recipientName: recipientName.value,
          phone: phone.value,
          addressLine: addressLine.value,
          province: province.value,
          postalCode: postalCode.value,
          isDefault: savedAddresses.value.length === 0,
        })
        .catch(() => {})
    }

    const created = await placeOrderUseCase.execute({
      recipientName: recipientName.value,
      phone: phone.value,
      addressLine: addressLine.value,
      province: province.value,
      postalCode: postalCode.value,
      idempotencyKey: idempotencyKey.value,
      couponCode: appliedPreview.value?.couponCode,
      expectedTotalSatang: payableTotalSatang.value,
    })
    cartStore.resetLocalState()
    await router.push(`/orders/${created.id}`)
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Checkout failed.')
    if (err instanceof AppError && err.code === 'order_total_changed') {
      await cartStore.loadCart()
      if (appliedPreview.value) await handleApplyCoupon()
    }
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <CheckoutSkeleton v-if="isPreparing" />

  <div v-else class="grid grid-cols-1 gap-6 lg:grid-cols-3">
    <div class="lg:col-span-2">
      <BaseCard>
        <template #header>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h1 class="text-xl font-bold text-ink-primary">{{ t('Checkout & Stock Reservation') }}</h1>
            <BaseBadge variant="brand">{{ t('Idempotent Atomic Transaction') }}</BaseBadge>
          </div>
        </template>

        <div v-if="savedAddresses.length > 0" class="mb-5 flex flex-col gap-2">
          <span class="text-xs font-semibold tracking-wider text-ink-secondary uppercase">
            {{ t('Saved Shipping Addresses') }}
          </span>
          <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <button
              v-for="addr in savedAddresses"
              :key="addr.id"
              type="button"
              :class="[
                'flex flex-col gap-1 rounded-control border p-3 text-left text-xs transition',
                selectedAddressId === addr.id
                  ? 'border-brand-600 bg-brand-50/40'
                  : 'border-line-subtle bg-surface-muted hover:border-brand-500',
              ]"
              @click="applySavedAddress(addr)"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="font-bold text-ink-primary">{{ addr.label }}</span>
                <BaseBadge v-if="addr.isDefault" variant="success">{{ t('Default') }}</BaseBadge>
              </div>
              <span class="text-ink-secondary">{{ addr.recipientName }} ({{ addr.phone }})</span>
              <span class="truncate text-ink-muted">
                {{ addr.addressLine }}, {{ addr.province }} {{ addr.postalCode }}
              </span>
            </button>
          </div>
        </div>

        <form class="flex flex-col gap-4" @submit.prevent="handlePlaceOrder">
          <div
            v-if="errorMessage"
            role="alert"
            class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
          >
            {{ errorMessage }}
          </div>

          <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
            <BaseInput
              id="chk-recipient"
              v-model="recipientName"
              :label="t('Recipient name')"
              required
              @update:model-value="selectedAddressId = null"
            />
            <BaseInput
              id="chk-phone"
              v-model="phone"
              :label="t('Phone number')"
              required
              @update:model-value="selectedAddressId = null"
            />
          </div>

          <BaseInput
            id="chk-address"
            v-model="addressLine"
            :label="t('Street address')"
            placeholder="99/1 Sukhumvit Road, Khlong Toei"
            required
            @update:model-value="selectedAddressId = null"
          />

          <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
            <BaseInput
              id="chk-province"
              v-model="province"
              :label="t('Province')"
              required
              @update:model-value="selectedAddressId = null"
            />
            <BaseInput
              id="chk-postal"
              v-model="postalCode"
              :label="t('Postal code')"
              required
              @update:model-value="selectedAddressId = null"
            />
          </div>

          <label
            v-if="!selectedAddressId"
            class="flex flex-wrap items-center gap-2 text-xs text-ink-secondary"
          >
            <input v-model="saveAddressToBook" type="checkbox" class="size-4" />
            {{ t('Save to my address book as') }}
            <input
              v-model="addressLabel"
              type="text"
              class="w-28 rounded-control border border-line-strong bg-surface-card px-2 py-1 text-xs text-ink-primary"
            />
          </label>

          <p class="text-xs text-ink-muted">
            {{ t('Placing this order locks SKU inventory for 15 minutes and splits items into') }}
            <strong>{{ cartStore.vendorGroups.length }}</strong> {{ t('independent seller sub-orders.') }}
          </p>

          <BaseButton type="submit" :loading="isSubmitting" full-width>
            {{ t('Reserve Stock & Place Order ({amount})', { amount: formatSatangToThb(payableTotalSatang) }) }}
          </BaseButton>
        </form>
      </BaseCard>
    </div>

    <div class="flex flex-col gap-4">
      <BaseCard>
        <template #header>
          <h2 class="text-base font-bold text-ink-primary">{{ t('Promo Code') }}</h2>
        </template>
        <div class="flex flex-col gap-2">
          <div class="flex gap-2">
            <input
              v-model="couponInput"
              type="text"
              :aria-label="t('Promo code')"
              placeholder="e.g. WELCOME10"
              class="w-full min-w-0 rounded-control border border-line-strong bg-surface-card px-3 py-2 font-mono text-xs text-ink-primary uppercase"
            />
            <BaseButton
              variant="secondary"
              size="sm"
              :loading="isCheckingCoupon"
              @click="handleApplyCoupon"
            >
              {{ t('Apply') }}
            </BaseButton>
          </div>
          <p v-if="couponError" class="text-xs font-medium text-status-danger-fg">
            {{ couponError }}
          </p>
          <div
            v-if="appliedPreview"
            class="flex items-center justify-between rounded-control bg-status-success-bg px-3 py-2 text-xs font-medium text-status-success-fg"
          >
            <span>
              {{ appliedPreview.couponCode }} (-{{ formatSatangToThb(appliedPreview.discountSatang) }})
            </span>
            <button type="button" class="underline" @click="clearCoupon">{{ t('Remove') }}</button>
          </div>
        </div>
      </BaseCard>

      <BaseCard>
        <template #header>
          <h2 class="text-base font-bold text-ink-primary">{{ t('Vendor Shipments Preview') }}</h2>
        </template>

        <div class="flex flex-col gap-4 text-sm">
          <div
            v-for="group in cartStore.vendorGroups"
            :key="group.storeId"
            class="rounded-control border border-line-subtle bg-surface-muted p-3"
          >
            <div class="font-bold text-ink-primary">{{ group.storeName }}</div>
            <ul class="mt-1.5 flex flex-col gap-1 text-xs text-ink-secondary">
              <li v-for="item in group.items" :key="item.skuId" class="flex justify-between">
                <span>{{ item.productName }} &times; {{ item.quantity }}</span>
                <span>{{ formatSatangToThb(item.lineTotalSatang) }}</span>
              </li>
              <li class="flex justify-between">
                <span>{{ t('Shipping') }}</span>
                <span>{{ formatSatangToThb(group.shippingFeeSatang) }}</span>
              </li>
            </ul>
          </div>

          <div class="flex flex-col gap-1.5 border-t border-line-subtle pt-3">
            <div class="flex justify-between text-xs text-ink-secondary">
              <span>{{ t('Subtotal') }}</span>
              <span class="font-mono tabular-nums">{{ formatSatangToThb(cartStore.subtotalSatang) }}</span>
            </div>
            <div class="flex justify-between text-xs text-ink-secondary">
              <span>{{ t('Shipping') }}</span>
              <span class="font-mono tabular-nums">{{ formatSatangToThb(cartStore.shippingFeeSatang) }}</span>
            </div>
            <div
              v-if="appliedPreview"
              class="flex justify-between text-xs font-semibold text-status-success-fg"
            >
              <span>{{ t('Coupon ({couponCode})', { couponCode: appliedPreview.couponCode }) }}</span>
              <span class="font-mono tabular-nums">
                -{{ formatSatangToThb(appliedPreview.discountSatang) }}
              </span>
            </div>
            <div class="flex justify-between font-bold">
              <span>{{ t('Total') }}</span>
              <span class="font-mono tabular-nums text-brand-700">
                {{ formatSatangToThb(payableTotalSatang) }}
              </span>
            </div>
          </div>
        </div>
      </BaseCard>
    </div>
  </div>
</template>
