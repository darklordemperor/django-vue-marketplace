<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { t } from '@/core/i18n'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import LoginForm from '../components/LoginForm.vue'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()
const cartStore = useCartStore()
const router = useRouter()
const route = useRoute()

onMounted(() => {
  authStore.clearErrors()
})

async function handleLogin(payload: { email: string; password: string }): Promise<void> {
  const ok = await authStore.login(payload)
  if (!ok) {
    return
  }
  await cartStore.mergeAfterAuth()
  const redirectTarget = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
  await router.push(redirectTarget)
}
</script>

<template>
  <div class="mx-auto max-w-md py-10">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">{{ t('Sign in to Marketplace') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Access your orders, seller portal, or platform dashboard.') }}
        </p>
      </template>

      <LoginForm
        :loading="authStore.isLoading"
        :error-message="authStore.errorMessage"
        :field-errors="authStore.fieldErrors"
        @submit="handleLogin"
      />

      <template #footer>
        <p class="text-center text-sm text-ink-secondary">
          {{ t('New to the marketplace?') }}
          <RouterLink to="/auth/register" class="font-semibold text-brand-600 hover:text-brand-700">
            {{ t('Create an account') }}
          </RouterLink>
        </p>
      </template>
    </BaseCard>
  </div>
</template>
