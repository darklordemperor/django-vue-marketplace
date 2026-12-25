<script setup lang="ts">
import { t, tMessage } from '@/core/i18n'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

export interface SelectOption {
  readonly value: string
  readonly label: string
}

const model = defineModel<string>({ required: true })

const props = withDefaults(
  defineProps<{
    id?: string
    label?: string
    ariaLabel?: string
    placeholder?: string
    options: readonly SelectOption[]
    disabled?: boolean
    required?: boolean
    error?: string
  }>(),
  {
    id: undefined,
    label: '',
    ariaLabel: '',
    placeholder: undefined,
    disabled: false,
    required: false,
    error: '',
  },
)

const rootRef = ref<HTMLElement | null>(null)
const isOpen = ref(false)
const activeIndex = ref(0)

const selectedLabel = computed(() => {
  const found = props.options.find((opt) => opt.value === model.value)
  return found ? found.label : (props.placeholder ?? t('Select an option'))
})

const hasSelectedMatch = computed(() => props.options.some((opt) => opt.value === model.value))

function syncActiveIndex(): void {
  const idx = props.options.findIndex((opt) => opt.value === model.value)
  activeIndex.value = idx >= 0 ? idx : 0
}

function toggleOpen(): void {
  if (props.disabled) return
  isOpen.value = !isOpen.value
  if (isOpen.value) {
    syncActiveIndex()
  }
}

function closeMenu(): void {
  isOpen.value = false
}

function chooseOption(val: string): void {
  model.value = val
  closeMenu()
}

function onTriggerKeydown(event: KeyboardEvent): void {
  if (props.disabled) return

  if (event.key === 'Escape') {
    if (isOpen.value) {
      event.preventDefault()
      closeMenu()
    }
    return
  }

  if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (!isOpen.value) {
      isOpen.value = true
      syncActiveIndex()
    } else if (props.options.length > 0) {
      activeIndex.value = (activeIndex.value + 1) % props.options.length
    }
    return
  }

  if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (!isOpen.value) {
      isOpen.value = true
      syncActiveIndex()
    } else if (props.options.length > 0) {
      activeIndex.value = (activeIndex.value - 1 + props.options.length) % props.options.length
    }
    return
  }

  if ((event.key === 'Enter' || event.key === ' ') && isOpen.value) {
    event.preventDefault()
    const candidate = props.options[activeIndex.value]
    if (candidate) {
      chooseOption(candidate.value)
    }
  }
}

function handleDocumentPointerDown(event: Event): void {
  if (!isOpen.value || !rootRef.value) return
  const target = event.target as Node | null
  if (target && !rootRef.value.contains(target)) {
    closeMenu()
  }
}

onMounted(() => {
  document.addEventListener('pointerdown', handleDocumentPointerDown)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handleDocumentPointerDown)
})
</script>

<template>
  <div ref="rootRef" class="relative flex min-w-0 flex-col gap-1.5">
    <label v-if="label" :for="id" class="text-sm font-medium text-ink-primary">
      {{ label }}
      <span v-if="required" class="text-status-danger-fg">*</span>
    </label>

    <button
      :id="id"
      type="button"
      aria-haspopup="listbox"
      :aria-expanded="isOpen"
      :aria-label="ariaLabel || label || placeholder || t('Select an option')"
      :disabled="disabled"
      :class="[
        'flex w-full min-w-0 items-center justify-between gap-2 rounded-control border bg-surface-card px-3.5 py-2.5 text-left text-sm transition focus:outline-2 focus:outline-offset-0 disabled:cursor-not-allowed disabled:opacity-60',
        error
          ? 'border-status-danger-fg focus:outline-status-danger-fg'
          : isOpen
            ? 'border-brand-600 ring-2 ring-brand-600/20'
            : 'border-line-strong hover:border-brand-500 focus:border-brand-600 focus:outline-brand-600',
      ]"
      @click="toggleOpen"
      @keydown="onTriggerKeydown"
    >
      <span
        :class="[
          'truncate',
          hasSelectedMatch ? 'font-medium text-ink-primary' : 'text-ink-muted',
        ]"
      >
        {{ selectedLabel }}
      </span>

      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
        :class="[
          'size-4 shrink-0 text-ink-muted transition-transform duration-150',
          isOpen ? 'rotate-180 text-brand-600' : '',
        ]"
      >
        <path
          fill-rule="evenodd"
          d="M5.22 8.22a.75.75 0 0 1 1.06 0L10 11.94l3.72-3.72a.75.75 0 1 1 1.06 1.06l-4.25 4.25a.75.75 0 0 1-1.06 0L5.22 9.28a.75.75 0 0 1 0-1.06Z"
          clip-rule="evenodd"
        />
      </svg>
    </button>

    <ul
      v-if="isOpen"
      role="listbox"
      :aria-label="ariaLabel || label || placeholder || t('Select an option')"
      class="absolute top-full right-0 left-0 z-50 mt-1.5 max-h-64 overflow-y-auto rounded-card border border-line-strong bg-surface-card p-1.5 shadow-card"
    >
      <li
        v-for="(opt, idx) in options"
        :key="opt.value || `__empty_${idx}`"
        role="option"
        :aria-selected="opt.value === model"
        :class="[
          'flex cursor-pointer items-center justify-between gap-2 rounded-control px-3 py-2 text-sm transition',
          opt.value === model
            ? 'bg-brand-50 font-semibold text-brand-700'
            : idx === activeIndex
              ? 'bg-surface-muted text-ink-primary'
              : 'text-ink-primary hover:bg-surface-muted',
        ]"
        @mouseenter="activeIndex = idx"
        @click="chooseOption(opt.value)"
      >
        <span class="truncate">{{ opt.label }}</span>
        <svg
          v-if="opt.value === model"
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 20 20"
          fill="currentColor"
          aria-hidden="true"
          class="size-4 shrink-0 text-brand-600"
        >
          <path
            fill-rule="evenodd"
            d="M16.704 4.153a.75.75 0 0 1 .143 1.052l-8 10.5a.75.75 0 0 1-1.127.075l-4.5-4.5a.75.75 0 0 1 1.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 0 1 1.05-.143Z"
            clip-rule="evenodd"
          />
        </svg>
      </li>
    </ul>

    <p v-if="error" class="text-xs font-medium text-status-danger-fg">
      {{ tMessage(error) }}
    </p>
  </div>
</template>
