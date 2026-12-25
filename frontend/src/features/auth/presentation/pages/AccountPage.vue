<script setup lang="ts">
import { ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '../stores/auth.store'

const authStore = useAuthStore()

const currentPassword = ref('')
const newPassword = ref('')
const isSaving = ref(false)
const isDone = ref(false)
const errorMessage = ref<string | null>(null)
const fieldErrors = ref<Record<string, readonly string[]>>({})

async function changePassword(): Promise<void> {
  isSaving.value = true
  isDone.value = false
  errorMessage.value = null
  fieldErrors.value = {}
  try {
    await getContainer().authRepository.changePassword({
      currentPassword: currentPassword.value,
      newPassword: newPassword.value,
    })
    currentPassword.value = ''
    newPassword.value = ''
    isDone.value = true
  } catch (err) {
    if (err instanceof AppError && (err.fieldErrors.current_password || err.fieldErrors.password)) {
      fieldErrors.value = err.fieldErrors
    } else {
      errorMessage.value =
        err instanceof AppError ? tMessage(err.message) : t('Could not change the password.')
    }
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <div class="mx-auto flex max-w-md flex-col gap-6 py-6">
    <div>
      <h1 class="text-2xl font-bold text-ink-primary">{{ t('Your account') }}</h1>
      <p v-if="authStore.currentUser" class="mt-1 text-sm text-ink-secondary">
        {{ authStore.currentUser.fullName }} ({{ authStore.currentUser.email }})
      </p>
    </div>

    <BaseCard>
      <template #header>
        <h2 class="text-base font-bold text-ink-primary">{{ t('Change password') }}</h2>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Your other devices will be signed out.') }}
        </p>
      </template>

      <form class="flex flex-col gap-4" @submit.prevent="changePassword">
        <div
          v-if="errorMessage"
          role="alert"
          class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
        >
          {{ errorMessage }}
        </div>
        <div
          v-if="isDone"
          role="status"
          class="rounded-control bg-status-success-bg px-4 py-3 text-sm font-medium text-status-success-fg"
        >
          {{ t('Your password has been changed.') }}
        </div>
        <BaseInput
          id="account-current-password"
          v-model="currentPassword"
          :label="t('Current password')"
          type="password"
          autocomplete="current-password"
          :error="fieldErrors.current_password?.map(tMessage).join(' ')"
          required
        />
        <BaseInput
          id="account-new-password"
          v-model="newPassword"
          :label="t('New password')"
          type="password"
          autocomplete="new-password"
          :placeholder="t('At least 8 characters')"
          :error="fieldErrors.password?.map(tMessage).join(' ')"
          required
        />
        <BaseButton type="submit" :loading="isSaving" full-width>
          {{ t('Change password') }}
        </BaseButton>
      </form>
    </BaseCard>
  </div>
</template>
