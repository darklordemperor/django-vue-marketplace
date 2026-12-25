<script setup lang="ts">
import { onMounted } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { t } from '@/core/i18n'
import { useCartStore } from '@/features/cart/presentation/stores/cart.store'
import RegisterForm from '../components/RegisterForm.vue'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()
const cartStore = useCartStore()
const router = useRouter()

onMounted(() => {
  authStore.clearErrors()
})

async function handleRegister(payload: {
  email: string
  fullName: string
  password: string
}): Promise<void> {
  const ok = await authStore.register(payload)
  if (ok) {
    await cartStore.mergeAfterAuth()
    await router.push('/')
  }
}
</script>

<template>
  <div class="mx-auto max-w-md py-10">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">{{ t('Create your customer account') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Shop across verified multi-vendor stores with buyer protection.') }}
        </p>
      </template>

      <RegisterForm
        :loading="authStore.isLoading"
        :error-message="authStore.errorMessage"
        :field-errors="authStore.fieldErrors"
        @submit="handleRegister"
      />

      <template #footer>
        <p class="text-center text-sm text-ink-secondary">
          {{ t('Already have an account?') }}
          <RouterLink to="/auth/login" class="font-semibold text-brand-600 hover:text-brand-700">
            {{ t('Sign in') }}
          </RouterLink>
        </p>
      </template>
    </BaseCard>
  </div>
</template>
