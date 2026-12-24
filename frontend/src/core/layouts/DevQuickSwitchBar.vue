<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'

const HIDE_DEV_BAR_STORAGE_KEY = 'dvm_hide_dev_bar'

const authStore = useAuthStore()
const cartStore = useCartStore()
const route = useRoute()
const router = useRouter()
const isDevMode = import.meta.env.DEV

const isCollapsed = ref(
  typeof sessionStorage !== 'undefined' &&
    sessionStorage.getItem(HIDE_DEV_BAR_STORAGE_KEY) === '1',
)

const DEMO_ROLES = [
  { label: 'Buyer 1', email: 'buyer1@marketplace.local', targetPath: '/' },
  { label: 'Seller 1', email: 'seller1@marketplace.local', targetPath: '/seller' },
  { label: 'Admin', email: 'admin@marketplace.local', targetPath: '/admin' },
] as const

function setCollapsed(next: boolean): void {
  isCollapsed.value = next
  if (typeof sessionStorage !== 'undefined') {
    if (next) {
      sessionStorage.setItem(HIDE_DEV_BAR_STORAGE_KEY, '1')
    } else {
      sessionStorage.removeItem(HIDE_DEV_BAR_STORAGE_KEY)
    }
  }
}

async function quickSwitchDemoRole(email: string, targetPath: string): Promise<void> {
  const ok = await authStore.login({ email, password: 'Password123!' })
  if (ok) {
    await cartStore.loadCart()
    // Replace current entry so switching demo accounts never stacks incompatible role portals in Back history
    await router.replace(targetPath)
  }
}

async function switchToGuest(): Promise<void> {
  await authStore.logout()
  await cartStore.loadCart()
  const needsProtectedRoute = Boolean(
    route.meta.requiresAuth || (route.meta.roles && route.meta.roles.length > 0),
  )
  if (needsProtectedRoute) {
    await router.replace('/auth/login')
  }
}
</script>

<template>
  <template v-if="isDevMode">
    <div
      v-if="isCollapsed"
      class="flex justify-end border-b border-line-subtle bg-surface-muted px-4 py-1 text-[11px] sm:px-6"
    >
      <button
        type="button"
        aria-label="Show dev auto-login bar"
        class="font-mono font-semibold text-ink-secondary transition hover:text-ink-primary"
        @click="setCollapsed(false)"
      >
        Show DEV AUTO-LOGIN
      </button>
    </div>

    <div
      v-else
      class="border-b border-line-subtle bg-surface-muted px-4 py-1.5 text-xs sm:px-6"
    >
      <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-2">
          <span
            class="rounded-control bg-status-warning-bg px-1.5 py-0.5 font-mono text-[10px] font-bold tracking-wider text-status-warning-fg"
          >
            DEV AUTO-LOGIN
          </span>
          <span class="font-medium text-ink-secondary">1-click JWT test shortcut (dev only):</span>
        </div>

        <div class="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            :disabled="authStore.isLoading"
            :class="[
              'shrink-0 rounded-control px-2.5 py-1 font-semibold whitespace-nowrap transition',
              !authStore.isAuthenticated
                ? 'bg-brand-600 text-ink-inverse'
                : 'border border-line-subtle bg-surface-card text-ink-primary hover:border-brand-500',
            ]"
            @click="switchToGuest"
          >
            Guest (Signed out)
          </button>

          <button
            v-for="item in DEMO_ROLES"
            :key="item.email"
            type="button"
            :disabled="authStore.isLoading"
            :class="[
              'shrink-0 rounded-control px-2.5 py-1 font-semibold whitespace-nowrap transition',
              authStore.currentUser?.email === item.email
                ? 'bg-brand-600 text-ink-inverse'
                : 'border border-line-subtle bg-surface-card text-ink-primary hover:border-brand-500',
            ]"
            @click="quickSwitchDemoRole(item.email, item.targetPath)"
          >
            {{ item.label }}
          </button>

          <button
            type="button"
            aria-label="Hide dev auto-login bar"
            class="ml-1 shrink-0 rounded-control px-2 py-1 text-ink-muted transition hover:bg-surface-card hover:text-ink-primary"
            @click="setCollapsed(true)"
          >
            Hide
          </button>
        </div>
      </div>
    </div>
  </template>
</template>
