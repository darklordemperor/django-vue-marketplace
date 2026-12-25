<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import LocaleToggleButton from '@/core/design-system/LocaleToggleButton.vue'
import ThemeToggleButton from '@/core/design-system/ThemeToggleButton.vue'
import { t } from '@/core/i18n'
import DevQuickSwitchBar from '@/core/layouts/DevQuickSwitchBar.vue'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import NotificationBell from '@/features/notifications/presentation/components/NotificationBell.vue'

const authStore = useAuthStore()
</script>

<template>
  <div class="min-h-screen overflow-x-clip bg-surface-page">
    <DevQuickSwitchBar />

    <div class="grid min-h-[calc(100vh-37px)] grid-cols-1 md:grid-cols-[240px_1fr]">
      <aside class="border-b border-line-subtle bg-surface-card p-4 sm:p-6 md:border-r md:border-b-0">
        <div class="flex items-center justify-between gap-2">
          <span class="text-base font-bold whitespace-nowrap text-ink-primary">{{ t('Seller Studio') }}</span>
          <BaseBadge variant="success">{{ t('Seller') }}</BaseBadge>
        </div>
        <nav
          class="mt-4 flex flex-row gap-2 overflow-x-auto text-sm font-medium whitespace-nowrap text-ink-secondary md:mt-6 md:flex-col"
        >
          <RouterLink to="/seller" class="rounded-control px-3 py-2 hover:bg-surface-muted">
            {{ t('Overview') }}
          </RouterLink>
          <RouterLink to="/" class="rounded-control px-3 py-2 hover:bg-surface-muted">
            {{ t('Back to Storefront') }}
          </RouterLink>
        </nav>
      </aside>

      <div class="flex min-w-0 flex-col">
        <header
          class="flex flex-wrap items-center justify-between gap-3 border-b border-line-subtle bg-surface-card px-4 py-3.5 sm:px-6 lg:px-8"
        >
          <h2 class="text-sm font-semibold text-ink-secondary">
            {{ t('Vendor Fulfillment & Inventory') }}
          </h2>
          <div class="flex flex-wrap items-center gap-3">
            <LocaleToggleButton />
            <ThemeToggleButton />
            <NotificationBell />
            <span class="max-w-52 truncate text-sm font-medium text-ink-primary">
              {{ authStore.currentUser?.email }}
            </span>
          </div>
        </header>
        <main class="min-w-0 p-4 sm:p-6 lg:p-8">
          <RouterView />
        </main>
      </div>
    </div>
  </div>
</template>
