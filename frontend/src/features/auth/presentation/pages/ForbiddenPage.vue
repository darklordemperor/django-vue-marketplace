<script setup lang="ts">
import { RouterLink, useRoute } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { t, tLabel } from '@/core/i18n'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()
const route = useRoute()
</script>

<template>
  <div class="mx-auto max-w-lg py-10">
    <BaseCard>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h1 class="text-xl font-bold text-status-danger-fg">{{ t('403 — Access Denied') }}</h1>
        <BaseBadge v-if="authStore.userRole" variant="brand">
          {{ t('Role: {userRole}', { userRole: tLabel(authStore.userRole) }) }}
        </BaseBadge>
      </div>
      <p class="mt-2 text-sm text-ink-secondary">
        {{ t('Your active role') }}
        <strong v-if="authStore.userRole">({{ tLabel(authStore.userRole) }})</strong>
        {{ t('does not have permission to open') }}
        <code v-if="typeof route.query.attempted === 'string'">{{ route.query.attempted }}</code>
        <span v-else>{{ t('this portal') }}</span>.
      </p>
      <div class="mt-6 flex flex-wrap gap-2.5">
        <RouterLink to="/">
          <BaseButton variant="primary">{{ t('Go to Storefront') }}</BaseButton>
        </RouterLink>
        <RouterLink v-if="authStore.hasRole(['seller'])" to="/seller">
          <BaseButton variant="secondary">{{ t('Open Seller Studio') }}</BaseButton>
        </RouterLink>
        <RouterLink v-if="authStore.hasRole(['admin', 'staff'])" to="/admin">
          <BaseButton variant="secondary">{{ t('Open Admin Control Center') }}</BaseButton>
        </RouterLink>
      </div>
    </BaseCard>
  </div>
</template>
