import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { EMPTY_CART_VIEW, type CartView } from '../../domain/entities/cart'

export const useCartStore = defineStore('cart', () => {
  const cartView = ref<CartView>(EMPTY_CART_VIEW)
  const isLoading = ref(false)
  // Until then an empty cart only means that nobody has asked the server yet
  const hasLoaded = ref(false)
  const errorMessage = ref<string | null>(null)

  const totalItems = computed(() => cartView.value.totalItems)
  const subtotalSatang = computed(() => cartView.value.subtotalSatang)
  const shippingFeeSatang = computed(() => cartView.value.shippingFeeSatang)
  const totalSatang = computed(() => cartView.value.totalSatang)
  const vendorGroups = computed(() => cartView.value.vendorGroups)

  async function loadCart(): Promise<void> {
    const authStore = useAuthStore()
    isLoading.value = true
    errorMessage.value = null
    try {
      const { loadCartUseCase } = getContainer()
      cartView.value = await loadCartUseCase.execute(authStore.isAuthenticated)
    } catch (err) {
      errorMessage.value = err instanceof AppError ? err.message : 'Unable to load cart.'
    } finally {
      isLoading.value = false
      hasLoaded.value = true
    }
  }

  async function addItem(skuId: string, deltaQty = 1): Promise<boolean> {
    const existing = cartView.value.items.find((i) => i.skuId === skuId)
    const nextQty = (existing?.quantity ?? 0) + deltaQty
    return setQuantity(skuId, nextQty)
  }

  async function setQuantity(skuId: string, quantity: number): Promise<boolean> {
    const authStore = useAuthStore()
    isLoading.value = true
    errorMessage.value = null
    try {
      const { setCartItemQtyUseCase } = getContainer()
      cartView.value = await setCartItemQtyUseCase.execute({
        isAuthenticated: authStore.isAuthenticated,
        skuId,
        quantity,
      })
      return true
    } catch (err) {
      errorMessage.value = err instanceof AppError ? err.message : 'Unable to update cart item.'
      return false
    } finally {
      isLoading.value = false
    }
  }

  async function removeItem(skuId: string): Promise<void> {
    await setQuantity(skuId, 0)
  }

  async function mergeAfterAuth(): Promise<void> {
    isLoading.value = true
    errorMessage.value = null
    try {
      const { mergeGuestCartOnAuthUseCase } = getContainer()
      cartView.value = await mergeGuestCartOnAuthUseCase.execute()
    } catch {
      await loadCart()
    } finally {
      isLoading.value = false
    }
  }

  function resetLocalState(): void {
    cartView.value = EMPTY_CART_VIEW
    errorMessage.value = null
  }

  return {
    cartView,
    isLoading,
    hasLoaded,
    errorMessage,
    totalItems,
    subtotalSatang,
    shippingFeeSatang,
    totalSatang,
    vendorGroups,
    loadCart,
    addItem,
    setQuantity,
    removeItem,
    mergeAfterAuth,
    resetLocalState,
  }
})
