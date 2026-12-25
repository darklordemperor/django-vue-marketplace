<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import LocaleToggleButton from '@/core/design-system/LocaleToggleButton.vue'
import ThemeToggleButton from '@/core/design-system/ThemeToggleButton.vue'
import { t, tLabel } from '@/core/i18n'
import DevQuickSwitchBar from '@/core/layouts/DevQuickSwitchBar.vue'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'

const authStore = useAuthStore()
</script>

<template>
  <div class="min-h-screen overflow-x-clip bg-surface-page">
    <DevQuickSwitchBar />

    <div class="grid min-h-[calc(100vh-37px)] grid-cols-1 md:grid-cols-[240px_1fr]">
      <aside class="bg-surface-elevated p-4 text-ink-inverse sm:p-6">
        <div class="flex items-center justify-between gap-2">
          <span class="text-base font-bold whitespace-nowrap">{{ t('Platform Ops') }}</span>
          <BaseBadge variant="warning">{{ tLabel(authStore.currentUser?.role) }}</BaseBadge>
        </div>
        <nav
          class="mt-4 flex flex-row items-center gap-2 overflow-x-auto text-sm font-medium whitespace-nowrap md:mt-6 md:flex-col md:items-stretch"
        >
          <RouterLink to="/admin" class="rounded-control px-3 py-2 hover:bg-white/10">
            {{ t('Control Center') }}
          </RouterLink>
          <RouterLink to="/" class="rounded-control px-3 py-2 hover:bg-white/10">
            {{ t('Back to Storefront') }}
          </RouterLink>
          <div class="ml-auto md:mt-4 md:ml-0 md:border-t md:border-white/10 md:pt-4">
            <LocaleToggleButton />
            <ThemeToggleButton />
          </div>
        </nav>
      </aside>

      <main class="min-w-0 p-4 sm:p-6 lg:p-8">
        <RouterView />
      </main>
    </div>
  </div>
</template>
