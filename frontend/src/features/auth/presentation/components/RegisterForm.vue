<script setup lang="ts">
import { ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { t, tMessage } from '@/core/i18n'

defineProps<{
  loading: boolean
  errorMessage: string | null
  fieldErrors: Readonly<Record<string, readonly string[]>>
}>()

const emit = defineEmits<{
  submit: [payload: { email: string; fullName: string; password: string }]
}>()

const fullName = ref('')
const email = ref('')
const password = ref('')

function onSubmit(): void {
  emit('submit', {
    fullName: fullName.value,
    email: email.value,
    password: password.value,
  })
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
      id="register-full-name"
      v-model="fullName"
      :label="t('Full name')"
      autocomplete="name"
      placeholder="Somchai Jaidee"
      :error="fieldErrors.full_name?.[0]"
      required
    />

    <BaseInput
      id="register-email"
      v-model="email"
      :label="t('Email address')"
      type="email"
      autocomplete="email"
      placeholder="you@example.com"
      :error="fieldErrors.email?.[0]"
      required
    />

    <BaseInput
      id="register-password"
      v-model="password"
      :label="t('Password')"
      type="password"
      autocomplete="new-password"
      :placeholder="t('At least 8 characters')"
      :error="fieldErrors.password?.[0]"
      required
    />

    <BaseButton type="submit" :loading="loading" full-width> {{ t('Create customer account') }} </BaseButton>
  </form>
</template>
