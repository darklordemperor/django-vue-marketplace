<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'

const email = ref('')
const isSending = ref(false)
const isSent = ref(false)
const errorMessage = ref<string | null>(null)

async function requestLink(): Promise<void> {
  isSending.value = true
  errorMessage.value = null
  try {
    await getContainer().accountRecoveryRepository.requestPasswordReset(email.value.trim())
    isSent.value = true
  } catch (err) {
    errorMessage.value = err instanceof AppError ? err.message : 'Could not request a reset link.'
  } finally {
    isSending.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-md py-10">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">Reset your password</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          Enter your account email and we'll send you a link to choose a new password.
        </p>
      </template>

      <p v-if="isSent" role="status" class="text-sm text-ink-primary">
        If an account exists for <strong>{{ email }}</strong>, a reset link is on its way. It expires
        in 60 minutes.
      </p>

      <form v-else class="flex flex-col gap-4" @submit.prevent="requestLink">
        <div
          v-if="errorMessage"
          role="alert"
          class="rounded-control border border-status-danger-fg/30 bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
        >
          {{ errorMessage }}
        </div>
        <BaseInput
          id="forgot-email"
          v-model="email"
          label="Email address"
          type="email"
          autocomplete="email"
          placeholder="you@example.com"
          required
        />
        <BaseButton type="submit" :loading="isSending" full-width>Send reset link</BaseButton>
      </form>

      <template #footer>
        <p class="text-center text-sm">
          <RouterLink to="/auth/login" class="font-semibold text-brand-600 hover:text-brand-700">
            Back to sign in
          </RouterLink>
        </p>
      </template>
    </BaseCard>
  </div>
</template>
