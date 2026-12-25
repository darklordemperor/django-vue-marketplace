<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { t, tMessage } from '@/core/i18n'

defineProps<{
  loading: boolean
  errorMessage: string | null
  fieldErrors: Readonly<Record<string, readonly string[]>>
}>()

const emit = defineEmits<{
  submit: [payload: { email: string; password: string }]
}>()

const email = ref('')
const password = ref('')

function onSubmit(): void {
  emit('submit', { email: email.value, password: password.value })
}
</script>

<template>
  <form class="flex flex-col gap-4" @submit.prevent="onSubmit">
    <div
      v-if="errorMessage"
      role="alert"
      class="rounded-control border border-status-danger-fg/30 bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
    >
      {{ tMessage(errorMessage) }}
    </div>

    <BaseInput
      id="login-email"
      v-model="email"
      :label="t('Email address')"
      type="email"
      autocomplete="email"
      placeholder="you@example.com"
      :error="fieldErrors.email?.[0]"
      required
    />

    <BaseInput
      id="login-password"
      v-model="password"
      :label="t('Password')"
      type="password"
      autocomplete="current-password"
      :placeholder="t('Enter your password')"
      :error="fieldErrors.password?.[0]"
      required
    />

    <RouterLink
      to="/auth/forgot-password"
      class="self-end text-sm font-medium text-brand-600 hover:text-brand-700"
    >
      {{ t('Forgot your password?') }}
    </RouterLink>

    <BaseButton type="submit" :loading="loading" full-width> {{ t('Sign in') }} </BaseButton>
  </form>
</template>
