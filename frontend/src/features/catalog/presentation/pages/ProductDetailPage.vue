<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatSatangToThb } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import type { ProductDetail, ProductImage, ProductSku } from '../../domain/entities/catalog'
import ProductReviewsSection from '@/features/reviews/presentation/components/ProductReviewsSection.vue'
import SkuVariantPicker from '../components/SkuVariantPicker.vue'
import { useWishlistStore } from '../stores/wishlist.store'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const cartStore = useCartStore()
const wishlistStore = useWishlistStore()

const product = ref<ProductDetail | null>(null)
const selectedSkuId = ref('')
const activeImageId = ref<string | null>(null)
const quantity = ref(1)
const addedNotice = ref(false)
const restockAlertNotice = ref(false)
const isLoading = ref(true)
const errorMessage = ref<string | null>(null)

const selectedSku = computed<ProductSku | null>(() => {
  if (!product.value) {
    return null
  }
  return (
    product.value.skus.find((s) => s.id === selectedSkuId.value) ??
    product.value.skus[0] ??
    null
  )
})

const activeImage = computed<ProductImage | null>(() => {
  if (!product.value || product.value.images.length === 0) return null
  return (
    product.value.images.find((img) => img.id === activeImageId.value) ??
    product.value.images.find((img) => img.isPrimary) ??
    product.value.images[0] ??
    null
  )
})

async function handleAddToCart(): Promise<void> {
  if (!selectedSku.value) return
  addedNotice.value = false
  const ok = await cartStore.addItem(selectedSku.value.id, quantity.value)
  if (ok) {
    addedNotice.value = true
  }
}

async function handleBuyNow(): Promise<void> {
  if (!selectedSku.value) return
  const ok = await cartStore.addItem(selectedSku.value.id, quantity.value)
  if (ok) {
    await router.push('/cart')
  }
}

async function handleRestockAlert(): Promise<void> {
  if (!product.value) return
  const ok = await wishlistStore.subscribeBackInStock(product.value.id)
  if (ok) {
    restockAlertNotice.value = true
  }
}

onMounted(async () => {
  const slug = String(route.params.slug ?? '')
  isLoading.value = true
  errorMessage.value = null
  try {
    const { catalogRepository } = getContainer()
    const detail = await catalogRepository.getProductBySlug(slug)
    product.value = detail
    selectedSkuId.value = detail.skus[0]?.id ?? ''
    activeImageId.value = detail.images[0]?.id ?? null
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Product not found.')
  } finally {
    isLoading.value = false
  }
})
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <RouterLink to="/" class="text-sm font-medium text-brand-600 hover:text-brand-700">
        {{ t('← Back to Catalog') }}
      </RouterLink>
    </div>

    <div v-if="isLoading" class="py-12 text-center text-sm text-ink-secondary">
      {{ t('Loading product details...') }}
    </div>

    <BaseCard v-else-if="errorMessage">
      <p class="text-sm font-medium text-status-danger-fg">{{ errorMessage }}</p>
    </BaseCard>

    <BaseCard v-else-if="product">
      <div class="flex flex-col gap-6">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex flex-wrap items-center gap-2">
            <BaseBadge variant="brand">{{ product.categoryName }}</BaseBadge>
            <span class="text-xs font-medium text-ink-muted">
              {{ t('Store:') }}
              <RouterLink
                v-if="product.storeSlug"
                :to="`/stores/${product.storeSlug}`"
                class="font-semibold text-brand-600 hover:underline"
              >
                {{ product.storeName }}
              </RouterLink>
              <strong v-else class="text-ink-primary">{{ product.storeName }}</strong>
            </span>
          </div>
          <BaseBadge :variant="selectedSku && selectedSku.availableQty > 0 ? 'success' : 'danger'">
            {{
              selectedSku && selectedSku.availableQty > 0
                ? t('{count} available', { count: selectedSku.availableQty })
                : t('Out of stock')
            }}
          </BaseBadge>
        </div>

        <div v-if="product.images.length > 0" class="flex flex-col gap-3">
          <div
            class="aspect-[16/9] max-h-96 w-full overflow-hidden rounded-card border border-line-subtle bg-surface-muted"
          >
            <img
              v-if="activeImage"
              :src="activeImage.url"
              :alt="activeImage.altText || product.name"
              class="h-full w-full object-contain"
            />
          </div>
          <div v-if="product.images.length > 1" class="flex flex-wrap gap-2">
            <button
              v-for="img in product.images"
              :key="img.id"
              type="button"
              :class="[
                'h-16 w-24 overflow-hidden rounded-control border-2 bg-surface-muted transition',
                activeImage?.id === img.id
                  ? 'border-brand-600'
                  : 'border-line-subtle hover:border-brand-500',
              ]"
              @click="activeImageId = img.id"
            >
              <img :src="img.thumbnailUrl" :alt="img.altText" class="h-full w-full object-cover" />
            </button>
          </div>
        </div>

        <div>
          <h1 class="text-2xl font-bold text-ink-primary">{{ product.name }}</h1>
          <p class="mt-2 whitespace-pre-line text-sm text-ink-secondary">
            {{ product.description || t('No additional description provided.') }}
          </p>
        </div>

        <div
          v-if="selectedSku"
          class="rounded-control border border-line-subtle bg-surface-muted px-5 py-4"
        >
          <span class="text-xs font-medium text-ink-muted">{{ t('Selected SKU Price') }}</span>
          <div class="mt-0.5 font-mono text-2xl font-bold tabular-nums text-brand-700">
            {{ formatSatangToThb(selectedSku.priceSatang) }}
          </div>
        </div>

        <SkuVariantPicker v-model="selectedSkuId" :skus="product.skus" />

        <div
          v-if="cartStore.errorMessage"
          role="alert"
          class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
        >
          {{ tMessage(cartStore.errorMessage) }}
        </div>

        <div
          v-if="addedNotice"
          class="rounded-control bg-status-success-bg px-4 py-3 text-sm font-medium text-status-success-fg"
        >
          {{ t('Added to cart!') }}
          <RouterLink to="/cart" class="ml-2 underline">{{ t('View Cart') }}</RouterLink>
        </div>

        <div class="flex flex-wrap items-center gap-3 border-t border-line-subtle pt-4">
          <div class="flex items-center gap-2">
            <label for="buy-qty" class="text-sm font-medium text-ink-secondary">{{ t('Qty:') }}</label>
            <input
              id="buy-qty"
              v-model.number="quantity"
              type="number"
              min="1"
              :max="selectedSku?.availableQty ?? 99"
              class="w-20 rounded-control border border-line-strong bg-surface-card px-3 py-2 text-sm text-ink-primary"
            />
          </div>

          <BaseButton
            :loading="cartStore.isLoading"
            :disabled="!selectedSku || selectedSku.availableQty <= 0"
            @click="handleAddToCart"
          >
            {{ t('Add to Cart') }}
          </BaseButton>

          <BaseButton
            variant="secondary"
            :loading="cartStore.isLoading"
            :disabled="!selectedSku || selectedSku.availableQty <= 0"
            @click="handleBuyNow"
          >
            {{ t('Buy Now') }}
          </BaseButton>

          <BaseButton
            v-if="authStore.isAuthenticated"
            variant="ghost"
            size="sm"
            @click="wishlistStore.toggleWishlist(product.id)"
          >
            {{ wishlistStore.isSaved(product.id) ? t('Saved in Wishlist') : t('Save to Wishlist') }}
          </BaseButton>

          <BaseButton
            v-if="authStore.isAuthenticated && selectedSku && selectedSku.availableQty <= 0"
            variant="secondary"
            size="sm"
            @click="handleRestockAlert"
          >
            {{ restockAlertNotice ? t('Back-in-Stock Alert Active') : t('Notify Me When Back in Stock') }}
          </BaseButton>
        </div>
      </div>
    </BaseCard>

    <ProductReviewsSection v-if="product" :product-id="product.id" />
  </div>
</template>
