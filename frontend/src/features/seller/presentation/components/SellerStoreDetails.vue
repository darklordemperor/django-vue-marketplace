<script setup lang="ts">
import { ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tMessage } from '@/core/i18n'
import type { VendorStore } from '@/features/vendors/domain/entities/vendor'

const props = defineProps<{
  store: VendorStore
}>()

const storeName = ref(props.store.storeName)
const description = ref(props.store.description)
const shippingFeeThb = ref(String(props.store.shippingFeeSatang / 100))
const freeFromThb = ref(
  props.store.freeShippingFromSatang === null
    ? ''
    : String(props.store.freeShippingFromSatang / 100),
)
const isSaving = ref(false)
const feedback = ref<string | null>(null)
const errorMessage = ref<string | null>(null)

/** Unlike `parseThbToSatang`, keeps "not a number" apart from 0, which means free shipping. */
function toSatang(thb: string): number {
  return thb.trim() === '' ? Number.NaN : Math.round(Number(thb) * 100)
}

async function handleSave(): Promise<void> {
  feedback.value = null
  errorMessage.value = null
  const shippingFeeSatang = toSatang(shippingFeeThb.value)
  const freeShippingFromSatang = freeFromThb.value.trim() ? toSatang(freeFromThb.value) : null
  if (!Number.isFinite(shippingFeeSatang) || Number.isNaN(freeShippingFromSatang)) {
    errorMessage.value = t('Enter the shipping amounts as numbers.')
    return
  }
  isSaving.value = true
  try {
    await getContainer().vendorRepository.editMyStore({
      storeName: storeName.value.trim(),
      description: description.value.trim(),
      shippingFeeSatang,
      freeShippingFromSatang,
    })
    feedback.value = t('Your shop details were saved.')
  } catch (err) {
    errorMessage.value =
      err instanceof AppError ? tMessage(err.message) : t('Unable to save your shop details.')
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">{{ t('Shop details') }}</h2>
    </template>

    <form class="flex flex-col gap-4" @submit.prevent="handleSave">
      <div
        v-if="errorMessage"
        role="alert"
        class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
      >
        {{ errorMessage }}
      </div>
      <div
        v-if="feedback"
        role="status"
        class="rounded-control bg-status-success-bg px-4 py-3 text-sm font-medium text-status-success-fg"
      >
        {{ feedback }}
      </div>

      <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
        <BaseInput id="shop-name" v-model="storeName" :label="t('Store display name')" required />
        <BaseInput
          id="shop-shipping-fee"
          v-model="shippingFeeThb"
          :label="t('Shipping fee per order (THB)')"
          :placeholder="t('Enter 0 to ship for free.')"
          required
        />
        <BaseInput
          id="shop-free-shipping"
          v-model="freeFromThb"
          :label="t('Free shipping from (THB, optional)')"
          placeholder="500"
        />
      </div>

      <div class="flex flex-col gap-1.5">
        <label for="shop-description" class="text-sm font-medium text-ink-primary">
          {{ t('Store description') }}
        </label>
        <textarea
          id="shop-description"
          v-model="description"
          rows="2"
          maxlength="2000"
          class="rounded-control border border-line-strong bg-surface-card px-3.5 py-2 text-sm text-ink-primary"
        />
      </div>

      <div>
        <BaseButton type="submit" size="sm" :loading="isSaving">{{ t('Save shop details') }}</BaseButton>
      </div>
    </form>
  </BaseCard>
</template>
