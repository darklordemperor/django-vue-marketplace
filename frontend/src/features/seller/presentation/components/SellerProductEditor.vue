<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import BaseSelect, { type SelectOption } from '@/core/design-system/BaseSelect.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { parseThbToSatang } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import type { Category, ProductDetail } from '@/features/catalog/domain/entities/catalog'

const props = defineProps<{
  product: ProductDetail
  categories: readonly Category[]
}>()

const emit = defineEmits<{
  saved: []
  cancel: []
  reload: []
}>()

const categoryOptions = computed<readonly SelectOption[]>(() =>
  props.categories.map((cat) => ({ value: cat.id, label: cat.name })),
)

const name = ref(props.product.name)
const description = ref(props.product.description)
const categoryId = ref(props.product.categoryId)
const prices = reactive(
  props.product.skus.map((sku) => ({
    id: sku.id,
    skuCode: sku.skuCode,
    priceThb: String(sku.priceSatang / 100),
  })),
)
const isSaving = ref(false)
const isOutdated = ref(false)
const errorMessage = ref<string | null>(null)

async function handleSave(): Promise<void> {
  isSaving.value = true
  errorMessage.value = null
  try {
    await getContainer().editSellerProductUseCase.execute({
      productId: props.product.id,
      version: props.product.version,
      name: name.value,
      description: description.value,
      categoryId: categoryId.value,
      skus: prices.map((row) => ({ id: row.id, priceSatang: parseThbToSatang(row.priceThb) })),
    })
    emit('saved')
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Unable to save the product.')
    isOutdated.value = err instanceof AppError && err.code === 'product_changed'
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <form
    class="flex flex-col gap-3 rounded-control border border-line-subtle bg-surface-muted p-4"
    :aria-label="t('Edit {name}', { name: product.name })"
    @submit.prevent="handleSave"
  >
    <div
      v-if="errorMessage"
      role="alert"
      class="flex flex-wrap items-center justify-between gap-2 rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
    >
      {{ errorMessage }}
      <BaseButton v-if="isOutdated" variant="secondary" size="sm" @click="emit('reload')">
        {{ t('Load the latest version') }}
      </BaseButton>
    </div>

    <div class="grid grid-cols-1 gap-3 md:grid-cols-2">
      <BaseInput :id="`edit-name-${product.id}`" v-model="name" :label="t('Product title')" required />
      <BaseSelect
        :id="`edit-cat-${product.id}`"
        v-model="categoryId"
        :label="t('Category')"
        :options="categoryOptions"
        required
      />
    </div>

    <div class="flex flex-col gap-1.5">
      <label :for="`edit-desc-${product.id}`" class="text-sm font-medium text-ink-primary">
        {{ t('Description') }}
      </label>
      <textarea
        :id="`edit-desc-${product.id}`"
        v-model="description"
        rows="3"
        class="rounded-control border border-line-strong bg-surface-card px-3.5 py-2 text-sm text-ink-primary"
      />
    </div>

    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-4">
      <BaseInput
        v-for="row in prices"
        :id="`edit-price-${row.id}`"
        :key="row.id"
        v-model="row.priceThb"
        :label="t('Price of {skuCode} (THB)', { skuCode: row.skuCode })"
        required
      />
    </div>

    <div class="flex gap-2">
      <BaseButton type="submit" size="sm" :loading="isSaving" :disabled="isOutdated">
        {{ t('Save changes') }}
      </BaseButton>
      <BaseButton variant="ghost" size="sm" @click="emit('cancel')">{{ t('Cancel') }}</BaseButton>
    </div>
  </form>
</template>
