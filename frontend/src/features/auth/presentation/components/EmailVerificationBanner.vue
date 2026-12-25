<script setup lang="ts">
import { ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()
const isSending = ref(false)
const message = ref<string | null>(null)

async function resend(): Promise<void> {
  isSending.value = true
  try {
    await getContainer().accountRecoveryRepository.resendVerificationEmail()
    message.value = t('Sent. Check your inbox.')
  } catch (err) {
    message.value = err instanceof AppError ? tMessage(err.message) : t('Could not send the email.')
  } finally {
    isSending.value = false
  }
}
</script>

<template>
  <div
    v-if="authStore.currentUser && !authStore.currentUser.isEmailVerified"
    role="status"
    class="border-b border-line-subtle bg-status-warning-bg text-status-warning-fg"
  >
    <div
      class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 py-2 text-sm sm:px-6"
    >
      <span>
        {{ t('Please confirm your email address,') }} <strong>{{ authStore.currentUser.email }}</strong>.
      </span>
      <span v-if="message">{{ message }}</span>
      <BaseButton v-else variant="ghost" size="sm" :loading="isSending" @click="resend">
        {{ t('Send the email again') }}
      </BaseButton>
    </div>
  </div>
</template>
