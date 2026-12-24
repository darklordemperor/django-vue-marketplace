<script setup lang="ts">
import { RouterLink, useRoute } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()
const route = useRoute()
</script>

<template>
  <div class="mx-auto max-w-lg py-10">
    <BaseCard>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h1 class="text-xl font-bold text-status-danger-fg">403 — Access Denied</h1>
        <BaseBadge v-if="authStore.userRole" variant="brand">
          Role: {{ authStore.userRole }}
        </BaseBadge>
      </div>
      <p class="mt-2 text-sm text-ink-secondary">
        Your active role
        <strong v-if="authStore.userRole">({{ authStore.userRole }})</strong>
        does not have permission to open
        <code v-if="typeof route.query.attempted === 'string'">{{ route.query.attempted }}</code>
        <span v-else>this portal</span>.
      </p>
      <div class="mt-6 flex flex-wrap gap-2.5">
        <RouterLink to="/">
          <BaseButton variant="primary">Go to Storefront</BaseButton>
        </RouterLink>
        <RouterLink v-if="authStore.hasRole(['seller'])" to="/seller">
          <BaseButton variant="secondary">Open Seller Studio</BaseButton>
        </RouterLink>
        <RouterLink v-if="authStore.hasRole(['admin', 'staff'])" to="/admin">
          <BaseButton variant="secondary">Open Admin Control Center</BaseButton>
        </RouterLink>
      </div>
    </BaseCard>
  </div>
</template>
