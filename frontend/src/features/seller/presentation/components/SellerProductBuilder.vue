<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import BaseSelect, { type SelectOption } from '@/core/design-system/BaseSelect.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { parseThbToSatang } from '@/core/format/money'
import { t, tMessage } from '@/core/i18n'
import type { Category, ProductDetail } from '@/features/catalog/domain/entities/catalog'

const props = defineProps<{
  categories: readonly Category[]
}>()

const categoryOptions = computed<readonly SelectOption[]>(() =>
  props.categories.map((cat) => ({ value: cat.id, label: cat.name })),
)

const emit = defineEmits<{
  created: [product: ProductDetail]
}>()

interface DraftSkuRow {
  skuCode: string
  priceThb: string
  initialStock: string
  attrText: string
}

const categoryId = ref('')
const name = ref('')
const description = ref('')
const publishImmediately = ref(true)
const selectedImageFile = ref<File | null>(null)
const imagePreviewUrl = ref<string | null>(null)
const skuRows = reactive<DraftSkuRow[]>([
  { skuCode: '', priceThb: '990', initialStock: '10', attrText: 'color=Black, edition=Standard' },
])

function onImageFileSelected(event: Event): void {
  const input = event.target as HTMLInputElement | null
  const file = input?.files?.[0] ?? null
  if (imagePreviewUrl.value) {
    URL.revokeObjectURL(imagePreviewUrl.value)
    imagePreviewUrl.value = null
  }
  selectedImageFile.value = file
  if (file) {
    imagePreviewUrl.value = URL.createObjectURL(file)
  }
}

const isSubmitting = ref(false)
const errorMessage = ref<string | null>(null)

function addSkuRow(): void {
  skuRows.push({ skuCode: '', priceThb: '990', initialStock: '5', attrText: '' })
}

function removeSkuRow(idx: number): void {
  if (skuRows.length > 1) {
    skuRows.splice(idx, 1)
  }
}

function parseAttributes(raw: string): Record<string, string> {
  const out: Record<string, string> = {}
  for (const pair of raw.split(',')) {
    const [k, v] = pair.split('=')
    if (k?.trim() && v?.trim()) {
      out[k.trim()] = v.trim()
    }
  }
  return out
}

async function handleCreate(): Promise<void> {
  isSubmitting.value = true
  errorMessage.value = null
  try {
    const { createSellerProductUseCase, catalogRepository } = getContainer()
    let created = await createSellerProductUseCase.execute({
      categoryId: categoryId.value,
      name: name.value,
      description: description.value,
      publishImmediately: publishImmediately.value,
      skus: skuRows.map((row) => ({
        skuCode: row.skuCode,
        priceSatang: parseThbToSatang(row.priceThb),
        initialStock: Math.max(0, Number.parseInt(row.initialStock, 10) || 0),
        attributes: parseAttributes(row.attrText),
      })),
    })
    if (selectedImageFile.value) {
      const uploadedImg = await catalogRepository.uploadProductImage(
        created.id,
        selectedImageFile.value,
        { altText: created.name, isPrimary: true },
      )
      created = { ...created, images: [uploadedImg, ...created.images] }
    }
    name.value = ''
    description.value = ''
    selectedImageFile.value = null
    if (imagePreviewUrl.value) {
      URL.revokeObjectURL(imagePreviewUrl.value)
      imagePreviewUrl.value = null
    }
    skuRows.splice(0, skuRows.length, {
      skuCode: '',
      priceThb: '990',
      initialStock: '10',
      attrText: 'color=Black',
    })
    emit('created', created)
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Unable to create product.')
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">{{ t('Create Product + JSONB SKU Variants') }}</h2>
    </template>

    <form class="flex flex-col gap-4" @submit.prevent="handleCreate">
      <div
        v-if="errorMessage"
        role="alert"
        class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
      >
        {{ errorMessage }}
      </div>

      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <BaseInput
          id="seller-prod-name"
          v-model="name"
          :label="t('Product title')"
          placeholder="Studio Planar Headphones X1"
          required
        />

        <BaseSelect
          id="seller-prod-cat"
          v-model="categoryId"
          :label="t('Category')"
          :placeholder="t('Select category')"
          :options="categoryOptions"
          required
        />
      </div>

      <div class="flex flex-col gap-1.5">
        <label for="seller-prod-desc" class="text-sm font-medium text-ink-primary">
          {{ t('Description') }}
        </label>
        <textarea
          id="seller-prod-desc"
          v-model="description"
          rows="2"
          class="rounded-control border border-line-strong bg-surface-card px-3.5 py-2 text-sm text-ink-primary"
        />
      </div>

      <div class="flex flex-col gap-2 rounded-control border border-dashed border-line-strong bg-surface-muted p-4">
        <label for="seller-prod-image" class="text-sm font-medium text-ink-primary">
          {{ t('Product Cover Image (PNG / JPEG / WebP, max 5 MB)') }}
        </label>
        <div class="flex flex-wrap items-center gap-4">
          <input
            id="seller-prod-image"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            class="text-xs text-ink-secondary file:mr-3 file:rounded-control file:border-0 file:bg-brand-600 file:px-3 file:py-1.5 file:font-semibold file:text-ink-inverse hover:file:bg-brand-hover"
            @change="onImageFileSelected"
          />
          <img
            v-if="imagePreviewUrl"
            :src="imagePreviewUrl"
            :alt="t('Selected product cover preview')"
            class="h-14 w-24 rounded-control border border-line-subtle object-cover"
          />
        </div>
      </div>

      <div class="flex flex-col gap-3 rounded-control border border-line-subtle bg-surface-muted p-4">
        <div class="flex items-center justify-between">
          <span class="text-sm font-bold text-ink-primary">{{ t('SKU Variants (PostgreSQL JSONB)') }}</span>
          <BaseButton variant="secondary" size="sm" @click="addSkuRow">{{ t('+ Add Variant') }}</BaseButton>
        </div>

        <div
          v-for="(row, idx) in skuRows"
          :key="idx"
          class="grid grid-cols-1 items-end gap-3 rounded-control border border-line-subtle bg-surface-card p-3 md:grid-cols-5"
        >
          <BaseInput
            :id="`sku-code-${idx}`"
            v-model="row.skuCode"
            :label="t('SKU Code')"
            placeholder="PLANAR-BLK-01"
            required
          />
          <BaseInput
            :id="`sku-price-${idx}`"
            v-model="row.priceThb"
            :label="t('Price (THB)')"
            placeholder="12900"
            required
          />
          <BaseInput
            :id="`sku-stock-${idx}`"
            v-model="row.initialStock"
            :label="t('Initial Stock')"
            placeholder="10"
            required
          />
          <BaseInput
            :id="`sku-attrs-${idx}`"
            v-model="row.attrText"
            :label="t('JSONB key=value')"
            placeholder="color=Black, cable=4.4mm"
          />
          <BaseButton
            variant="ghost"
            size="sm"
            :disabled="skuRows.length <= 1"
            @click="removeSkuRow(idx)"
          >
            {{ t('Remove') }}
          </BaseButton>
        </div>
      </div>

      <label class="flex items-center gap-2 text-sm text-ink-primary">
        <input v-model="publishImmediately" type="checkbox" class="size-4" />
        {{ t('Publish immediately to storefront') }}
      </label>

      <div>
        <BaseButton type="submit" :loading="isSubmitting">{{ t('Save Product & Provision Stock') }}</BaseButton>
      </div>
    </form>
  </BaseCard>
</template>
