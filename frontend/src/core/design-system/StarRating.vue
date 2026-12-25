<script setup lang="ts">
import { t } from '@/core/i18n'
const model = defineModel<number>({ default: 5 })

const props = withDefaults(
  defineProps<{
    readonly?: boolean
    label?: string
  }>(),
  {
    readonly: false,
    label: undefined,
  },
)

function selectStar(val: number): void {
  if (props.readonly) return
  model.value = val
}
</script>

<template>
  <div
    class="inline-flex items-center gap-1"
    :role="readonly ? 'img' : 'radiogroup'"
    :aria-label="readonly ? t('{count} out of 5 stars', { count: model }) : (label ?? t('Star rating'))"
  >
    <button
      v-for="star in 5"
      :key="star"
      type="button"
      :disabled="readonly"
      :aria-label="star === 1 ? t('1 star') : t('{count} stars', { count: star })"
      :aria-checked="!readonly ? model === star : undefined"
      :role="readonly ? undefined : 'radio'"
      :class="[
        'transition focus:outline-2 focus:outline-brand-600',
        readonly ? 'cursor-default' : 'cursor-pointer hover:scale-110',
        star <= Math.round(model) ? 'text-brand-500' : 'text-line-strong',
      ]"
      @click="selectStar(star)"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
        class="size-5"
      >
        <path
          fill-rule="evenodd"
          d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401Z"
          clip-rule="evenodd"
        />
      </svg>
    </button>
  </div>
</template>
