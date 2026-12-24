import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { getContainer } from '@/core/di/container'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { WishlistEntry } from '../../domain/entities/catalog'

export const useWishlistStore = defineStore('wishlist', () => {
  const entries = ref<readonly WishlistEntry[]>([])
  const optimisticIds = ref<Set<string>>(new Set())
  const isLoading = ref(false)

  const savedProductIds = computed(() => optimisticIds.value)
  const totalSaved = computed(() => optimisticIds.value.size)

  function isSaved(productId: string): boolean {
    return optimisticIds.value.has(productId)
  }

  async function loadWishlist(): Promise<void> {
    const authStore = useAuthStore()
    if (!authStore.isAuthenticated) {
      entries.value = []
      optimisticIds.value = new Set()
      return
    }
    isLoading.value = true
    try {
      const { catalogRepository } = getContainer()
      const loaded = await catalogRepository.listWishlist()
      entries.value = loaded
      optimisticIds.value = new Set(loaded.map((e) => e.productId))
    } catch {
      // Non-blocking background sync
    } finally {
      isLoading.value = false
    }
  }

  async function toggleWishlist(productId: string): Promise<boolean> {
    const authStore = useAuthStore()
    if (!authStore.isAuthenticated) return false

    const wasSaved = optimisticIds.value.has(productId)
    const next = new Set(optimisticIds.value)
    if (wasSaved) {
      next.delete(productId)
    } else {
      next.add(productId)
    }
    optimisticIds.value = next

    try {
      const { catalogRepository } = getContainer()
      if (wasSaved) {
        await catalogRepository.removeWishlistItem(productId)
        entries.value = entries.value.filter((e) => e.productId !== productId)
      } else {
        await catalogRepository.upsertWishlistItem(productId, false)
        await loadWishlist()
      }
      return true
    } catch {
      // Roll back optimistic state on error
      const rollback = new Set(optimisticIds.value)
      if (wasSaved) rollback.add(productId)
      else rollback.delete(productId)
      optimisticIds.value = rollback
      return false
    }
  }

  async function subscribeBackInStock(productId: string): Promise<boolean> {
    const authStore = useAuthStore()
    if (!authStore.isAuthenticated) return false
    try {
      const { catalogRepository } = getContainer()
      await catalogRepository.upsertWishlistItem(productId, true)
      await loadWishlist()
      return true
    } catch {
      return false
    }
  }

  return {
    entries,
    savedProductIds,
    totalSaved,
    isLoading,
    isSaved,
    loadWishlist,
    toggleWishlist,
    subscribeBackInStock,
  }
})
