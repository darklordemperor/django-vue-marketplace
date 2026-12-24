<script setup lang="ts">
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'

const authStore = useAuthStore()
</script>

<template>
  <div class="flex flex-col gap-6">
    <BaseCard>
      <div class="flex flex-col gap-3">
        <div class="flex items-center gap-2">
          <BaseBadge variant="brand">Phase 1 Ready</BaseBadge>
          <BaseBadge variant="success">Clean Architecture</BaseBadge>
        </div>
        <h1 class="text-2xl font-bold text-ink-primary">
          Multi-Vendor Marketplace Storefront
        </h1>
        <p class="max-w-2xl text-sm text-ink-secondary">
          Django 6.1 + DRF + PostgreSQL 18 (UUIDv7) Modular Monolith connected to Vue 3 +
          TypeScript + Tailwind CSS v4 with strict inward Clean Architecture boundaries.
        </p>

        <div
          v-if="authStore.currentUser"
          class="mt-2 rounded-control border border-line-subtle bg-surface-muted p-4 text-sm"
        >
          Signed in as <strong>{{ authStore.currentUser.fullName }}</strong>
          ({{ authStore.currentUser.email }}) — active role:
          <strong class="uppercase">{{ authStore.currentUser.role }}</strong>
        </div>
      </div>
    </BaseCard>
  </div>
</template>
