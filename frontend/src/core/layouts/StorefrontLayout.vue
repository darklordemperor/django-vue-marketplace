<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import LocaleToggleButton from '@/core/design-system/LocaleToggleButton.vue'
import ThemeToggleButton from '@/core/design-system/ThemeToggleButton.vue'
import { t, tLabel } from '@/core/i18n'
import DevQuickSwitchBar from '@/core/layouts/DevQuickSwitchBar.vue'
import EmailVerificationBanner from '@/features/auth/presentation/components/EmailVerificationBanner.vue'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import { useWishlistStore } from '@/features/catalog/presentation/stores/wishlist.store'
import NotificationBell from '@/features/notifications/presentation/components/NotificationBell.vue'

const authStore = useAuthStore()
const cartStore = useCartStore()
const wishlistStore = useWishlistStore()
const route = useRoute()
const router = useRouter()

const showCartButton = computed(() => {
  if (route.path.startsWith('/auth')) {
    return false
  }
  return !authStore.isAuthenticated || authStore.userRole === 'customer'
})

onMounted(async () => {
  if (!authStore.isInitialized) {
    await authStore.initializeSession()
  }
  await Promise.all([cartStore.loadCart(), wishlistStore.loadWishlist()])
})

async function handleLogout(): Promise<void> {
  await authStore.logout()
  await cartStore.loadCart()
  await router.replace('/auth/login')
}
</script>

<template>
  <div class="min-h-screen overflow-x-clip bg-surface-page">
    <DevQuickSwitchBar />
    <EmailVerificationBanner />

    <header class="border-b border-line-subtle bg-surface-card">
      <div
        class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-4 gap-y-2.5 px-4 py-3.5 sm:px-6"
      >
        <div class="flex min-w-0 items-center gap-6">
          <RouterLink
            to="/"
            class="shrink-0 text-base font-bold tracking-tight whitespace-nowrap text-ink-primary sm:text-lg"
          >
            DVM <span class="text-brand-600">{{ t('Marketplace') }}</span>
          </RouterLink>

          <nav class="hidden items-center gap-5 text-sm font-medium text-ink-secondary lg:flex">
            <RouterLink to="/" class="whitespace-nowrap hover:text-ink-primary">
              {{ t('Storefront') }}
            </RouterLink>
            <RouterLink
              v-if="authStore.isAuthenticated"
              to="/orders"
              class="whitespace-nowrap hover:text-ink-primary"
            >
              {{ t('My Orders') }}
            </RouterLink>
            <RouterLink
              v-if="authStore.isAuthenticated"
              to="/wishlist"
              class="whitespace-nowrap hover:text-ink-primary"
            >
              {{ t('Wishlist') }}{{ wishlistStore.totalSaved > 0 ? ` (${wishlistStore.totalSaved})` : '' }}
            </RouterLink>
            <RouterLink
              v-if="authStore.hasRole(['seller'])"
              to="/seller"
              class="whitespace-nowrap hover:text-ink-primary"
            >
              {{ t('Seller Portal') }}
            </RouterLink>
            <RouterLink
              v-if="authStore.hasRole(['admin', 'staff'])"
              to="/admin"
              class="whitespace-nowrap hover:text-ink-primary"
            >
              {{ t('Admin Portal') }}
            </RouterLink>
            <RouterLink
              v-if="authStore.isAuthenticated"
              to="/account"
              class="whitespace-nowrap hover:text-ink-primary"
            >
              {{ t('Account') }}
            </RouterLink>
          </nav>
        </div>

        <div class="flex flex-wrap items-center justify-end gap-2 sm:gap-2.5">
          <LocaleToggleButton />
          <ThemeToggleButton />
          <NotificationBell />

          <RouterLink v-if="showCartButton" to="/cart" class="shrink-0">
            <BaseButton variant="secondary" size="sm">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                aria-hidden="true"
                class="size-4 shrink-0 text-ink-secondary"
              >
                <path
                  d="M1 1.75A.75.75 0 0 1 1.75 1h1.628a1.75 1.75 0 0 1 1.734 1.51L5.18 3a65.25 65.25 0 0 1 13.36 1.412.75.75 0 0 1 .58.875 48.645 48.645 0 0 1-1.618 6.2.75.75 0 0 1-.712.513H6a2.503 2.503 0 0 0-2.292 1.5H17.25a.75.75 0 0 1 0 1.5H2.76a.75.75 0 0 1-.748-.807 4.002 4.002 0 0 1 2.716-3.486L3.626 2.716a.25.25 0 0 0-.248-.216H1.75A.75.75 0 0 1 1 1.75ZM6 17.5a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0ZM15.5 19a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z"
                />
              </svg>
              <span>{{ t('Cart') }}</span>
              <span
                v-if="cartStore.totalItems > 0"
                data-testid="cart-count-badge"
                class="inline-flex min-w-5 items-center justify-center rounded-full bg-brand-600 px-1.5 py-0.5 font-mono text-[11px] leading-none font-bold tabular-nums text-ink-inverse"
              >
                {{ cartStore.totalItems }}
              </span>
            </BaseButton>
          </RouterLink>

          <template v-if="authStore.currentUser">
            <span class="hidden max-w-44 truncate text-sm font-medium text-ink-primary xl:inline">
              {{ authStore.currentUser.fullName }}
            </span>
            <BaseBadge variant="brand">{{ tLabel(authStore.currentUser.role) }}</BaseBadge>
            <BaseButton variant="ghost" size="sm" @click="handleLogout">{{ t('Sign out') }}</BaseButton>
          </template>
          <template v-else>
            <RouterLink to="/auth/login" class="shrink-0">
              <BaseButton variant="ghost" size="sm">{{ t('Sign in') }}</BaseButton>
            </RouterLink>
            <RouterLink to="/auth/register" class="shrink-0">
              <BaseButton variant="primary" size="sm">{{ t('Register') }}</BaseButton>
            </RouterLink>
          </template>
        </div>
      </div>

      <!-- Compact mobile & tablet navigation row (< 1024px) -->
      <nav
        class="flex items-center gap-4 overflow-x-auto border-t border-line-subtle px-4 py-2 text-xs font-semibold whitespace-nowrap text-ink-secondary sm:px-6 lg:hidden"
      >
        <RouterLink to="/" class="hover:text-ink-primary">{{ t('Storefront') }}</RouterLink>
        <RouterLink
          v-if="authStore.isAuthenticated"
          to="/orders"
          class="hover:text-ink-primary"
        >
          {{ t('My Orders') }}
        </RouterLink>
        <RouterLink
          v-if="authStore.isAuthenticated"
          to="/wishlist"
          class="hover:text-ink-primary"
        >
          {{ t('Wishlist') }}
        </RouterLink>
        <RouterLink
          v-if="authStore.hasRole(['seller'])"
          to="/seller"
          class="hover:text-ink-primary"
        >
          {{ t('Seller Portal') }}
        </RouterLink>
        <RouterLink
          v-if="authStore.hasRole(['admin', 'staff'])"
          to="/admin"
          class="hover:text-ink-primary"
        >
          {{ t('Admin Portal') }}
        </RouterLink>
        <RouterLink v-if="authStore.isAuthenticated" to="/account" class="hover:text-ink-primary">
          {{ t('Account') }}
        </RouterLink>
      </nav>
    </header>

    <main class="mx-auto max-w-7xl px-4 py-6 sm:px-6 sm:py-8">
      <RouterView />
    </main>
  </div>
</template>
