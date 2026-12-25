<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { readLinkToken } from '../link-token'
import { useAuthStore } from '../stores/auth.store'

const route = useRoute()
const authStore = useAuthStore()
const token = readLinkToken(route.hash)

const newPassword = ref('')
const isSaving = ref(false)
const isDone = ref(false)
const errorMessage = ref<string | null>(token ? null : 'This link is incomplete.')
const passwordError = ref<string | undefined>()

async function savePassword(): Promise<void> {
  isSaving.value = true
  errorMessage.value = null
  passwordError.value = undefined
  try {
    await getContainer().accountRecoveryRepository.resetPassword(token, newPassword.value)
    isDone.value = true
    if (authStore.isAuthenticated) {
      // The reset ended this session on the server, so only the local copy is left to clear
      await authStore.logout().catch(() => undefined)
    }
  } catch (err) {
    if (err instanceof AppError && err.fieldErrors.password) {
      passwordError.value = err.fieldErrors.password.join(' ')
    } else {
      errorMessage.value = err instanceof AppError ? err.message : 'Could not change the password.'
    }
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-md py-10">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">Choose a new password</h1>
        <p class="mt-1 text-sm text-ink-secondary">This signs you out on every device.</p>
      </template>

      <div v-if="isDone" role="status" class="flex flex-col gap-4 text-sm text-ink-primary">
        <p>Your password has been changed.</p>
        <RouterLink to="/auth/login">
          <BaseButton full-width>Sign in</BaseButton>
        </RouterLink>
      </div>

      <form v-else class="flex flex-col gap-4" @submit.prevent="savePassword">
        <div
          v-if="errorMessage"
          role="alert"
          class="rounded-control border border-status-danger-fg/30 bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
        >
          {{ errorMessage }}
          <RouterLink to="/auth/forgot-password" class="underline">Request a new link</RouterLink>
        </div>
        <BaseInput
          id="reset-password"
          v-model="newPassword"
          label="New password"
          type="password"
          autocomplete="new-password"
          placeholder="At least 8 characters"
          :error="passwordError"
          required
        />
        <BaseButton type="submit" :loading="isSaving" :disabled="!token" full-width>
          Change password
        </BaseButton>
      </form>
    </BaseCard>
  </div>
</template>
