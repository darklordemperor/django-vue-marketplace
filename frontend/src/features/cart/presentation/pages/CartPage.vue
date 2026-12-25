<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { formatSatangToThb } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import CartSkeleton from '../components/CartSkeleton.vue'
import { useCartStore } from '../stores/cart.store'

const cartStore = useCartStore()
const authStore = useAuthStore()
const router = useRouter()

onMounted(() => {
  void cartStore.loadCart()
})

function goToCheckout(): void {
  if (!authStore.isAuthenticated) {
    void router.push({ path: '/auth/login', query: { redirect: '/checkout' } })
    return
  }
  void router.push('/checkout')
}
</script>

<template>
  <div class="flex flex-col gap-6">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-bold text-ink-primary">{{ t('Shopping Cart') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Items are grouped by vendor store so each seller ships independently.') }}
        </p>
      </div>
      <BaseBadge :variant="authStore.isAuthenticated ? 'success' : 'warning'">
        {{ authStore.isAuthenticated ? t('Synced Server Cart') : t('Guest Browser Cart') }}
      </BaseBadge>
    </div>

    <div
      v-if="cartStore.errorMessage"
      role="alert"
      class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
    >
      {{ tMessage(cartStore.errorMessage) }}
    </div>

    <CartSkeleton v-if="!cartStore.hasLoaded" />

    <BaseCard v-else-if="cartStore.totalItems === 0">
      <div class="py-10 text-center">
        <h2 class="text-base font-bold text-ink-primary">{{ t('Your cart is empty') }}</h2>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Browse verified vendor storefronts and add SKU variants to get started.') }}
        </p>
        <div class="mt-5">
          <RouterLink to="/">
            <BaseButton>{{ t('Explore Storefront') }}</BaseButton>
          </RouterLink>
        </div>
      </div>
    </BaseCard>

    <div v-else class="grid grid-cols-1 gap-6 lg:grid-cols-3">
      <div class="flex flex-col gap-5 lg:col-span-2">
        <BaseCard v-for="group in cartStore.vendorGroups" :key="group.storeId">
          <template #header>
            <div class="flex items-center justify-between">
              <span class="text-sm font-bold text-ink-primary">
                {{ t('Store: {storeName}', { storeName: group.storeName }) }}
              </span>
              <span class="text-xs font-semibold text-ink-secondary">
                {{ t('Shipment Subtotal: {amount}', { amount: formatSatangToThb(group.subtotalSatang) }) }}
                •
                {{
                  group.shippingFeeSatang > 0
                    ? t('Shipping {amount}', { amount: formatSatangToThb(group.shippingFeeSatang) })
                    : t('Free shipping')
                }}
              </span>
            </div>
          </template>

          <ul class="divide-y divide-line-subtle">
            <li
              v-for="item in group.items"
              :key="item.skuId"
              class="flex flex-col justify-between gap-4 py-4 sm:flex-row sm:items-center"
            >
              <div>
                <RouterLink
                  :to="`/products/${item.productSlug}`"
                  class="font-bold text-ink-primary hover:text-brand-600"
                >
                  {{ item.productName }}
                </RouterLink>
                <div class="mt-0.5 text-xs text-ink-muted">
                  <code>{{ item.skuCode }}</code>
                  <span v-if="Object.keys(item.attributes).length > 0">
                    •
                    {{
                      Object.entries(item.attributes)
                        .map(([k, v]) => `${k}: ${v}`)
                        .join(', ')
                    }}
                  </span>
                </div>
                <div class="mt-1 text-sm font-semibold text-brand-700">
                  {{ t('{amount} each', { amount: formatSatangToThb(item.unitPriceSatang) }) }}
                </div>
                <BaseBadge
                  v-if="!item.isStockSufficient"
                  variant="danger"
                >
                  {{ t('Only {availableQty} left in stock', { availableQty: item.availableQty }) }}
                </BaseBadge>
              </div>

              <div class="flex items-center gap-2">
                <BaseButton
                  variant="secondary"
                  size="sm"
                  :disabled="cartStore.isLoading"
                  @click="cartStore.setQuantity(item.skuId, item.quantity - 1)"
                >
                  -
                </BaseButton>
                <span class="w-8 text-center text-sm font-bold">{{ item.quantity }}</span>
                <BaseButton
                  variant="secondary"
                  size="sm"
                  :disabled="cartStore.isLoading || item.quantity >= item.availableQty"
                  @click="cartStore.setQuantity(item.skuId, item.quantity + 1)"
                >
                  +
                </BaseButton>
                <BaseButton
                  variant="ghost"
                  size="sm"
                  :disabled="cartStore.isLoading"
                  @click="cartStore.removeItem(item.skuId)"
                >
                  {{ t('Remove') }}
                </BaseButton>
              </div>
            </li>
          </ul>
        </BaseCard>
      </div>

      <div>
        <BaseCard>
          <template #header>
            <h2 class="text-base font-bold text-ink-primary">{{ t('Order Split Summary') }}</h2>
          </template>

          <div class="flex flex-col gap-3 text-sm">
            <div class="flex justify-between text-ink-secondary">
              <span>{{ t('Total Items') }}</span>
              <span class="font-semibold text-ink-primary">{{ cartStore.totalItems }}</span>
            </div>
            <div class="flex justify-between text-ink-secondary">
              <span>{{ t('Seller Shipments') }}</span>
              <span class="font-semibold text-ink-primary">
                {{ cartStore.vendorGroups.length }}
              </span>
            </div>
            <div class="flex justify-between text-ink-secondary">
              <span>{{ t('Shipping') }}</span>
              <span class="font-semibold text-ink-primary">
                {{ formatSatangToThb(cartStore.shippingFeeSatang) }}
              </span>
            </div>
            <div
              class="flex justify-between border-t border-line-subtle pt-3 text-base font-bold text-ink-primary"
            >
              <span>{{ t('Grand Total') }}</span>
              <span class="text-brand-700">
                {{ formatSatangToThb(cartStore.totalSatang) }}
              </span>
            </div>

            <div class="pt-3">
              <BaseButton full-width @click="goToCheckout">
                {{
                  authStore.isAuthenticated
                    ? t('Proceed to Checkout')
                    : t('Sign in & Merge Cart to Checkout')
                }}
              </BaseButton>
            </div>
          </div>
        </BaseCard>
      </div>
    </div>
  </div>
</template>
