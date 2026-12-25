<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tMessage } from '@/core/i18n'
import { readLinkToken } from '../link-token'
import { useAuthStore } from '../stores/auth.store'

const route = useRoute()
const authStore = useAuthStore()
const isChecking = ref(true)
const errorMessage = ref<string | null>(null)

onMounted(async () => {
  try {
    await getContainer().accountRecoveryRepository.verifyEmail(readLinkToken(route.hash))
    await authStore.refreshCurrentUser()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Could not confirm your email.')
  } finally {
    isChecking.value = false
  }
})
</script>

<template>
  <div class="mx-auto max-w-md py-10">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">{{ t('Confirm your email') }}</h1>
      </template>

      <p v-if="isChecking" class="text-sm text-ink-secondary">{{ t('Checking your link...') }}</p>
      <p v-else-if="errorMessage" role="alert" class="text-sm font-medium text-status-danger-fg">
        {{ errorMessage }}
      </p>
      <p v-else role="status" class="text-sm text-ink-primary">{{ t('Your email address is confirmed.') }}</p>

      <template #footer>
        <RouterLink to="/">
          <BaseButton variant="secondary" full-width>{{ t('Go to Storefront') }}</BaseButton>
        </RouterLink>
      </template>
    </BaseCard>
  </div>
</template>
