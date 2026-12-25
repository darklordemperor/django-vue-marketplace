<script setup lang="ts">
import { tMessage } from '@/core/i18n'
const model = defineModel<string>({ required: true })

withDefaults(
  defineProps<{
    id: string
    label: string
    type?: 'text' | 'email' | 'password'
    placeholder?: string
    autocomplete?: string
    error?: string
    required?: boolean
  }>(),
  {
    type: 'text',
    placeholder: '',
    autocomplete: 'off',
    error: '',
    required: false,
  },
)
</script>

<template>
  <div class="flex flex-col gap-1.5">
    <label :for="id" class="text-sm font-medium text-ink-primary">
      {{ label }}
      <span v-if="required" class="text-status-danger-fg">*</span>
    </label>
    <input
      :id="id"
      v-model="model"
      :type="type"
      :placeholder="placeholder"
      :autocomplete="autocomplete"
      :required="required"
      :aria-invalid="Boolean(error)"
      :aria-describedby="error ? `${id}-error` : undefined"
      :class="[
        'w-full rounded-control border bg-surface-card px-3.5 py-2.5 text-sm text-ink-primary transition placeholder:text-ink-muted focus:outline-2 focus:outline-offset-0',
        error
          ? 'border-status-danger-fg focus:outline-status-danger-fg'
          : 'border-line-strong focus:border-brand-600 focus:outline-brand-600',
      ]"
    />
    <p v-if="error" :id="`${id}-error`" class="text-xs font-medium text-status-danger-fg">
      {{ tMessage(error) }}
    </p>
  </div>
</template>
