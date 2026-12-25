<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tLabel, tMessage } from '@/core/i18n'
import type { ProductImportJob } from '@/features/catalog/domain/entities/catalog'

const props = defineProps<{
  jobs: readonly ProductImportJob[]
}>()

const emit = defineEmits<{
  imported: []
}>()

const csvText = ref(
  'name,category_slug,sku_code,price_thb,initial_stock,description,attributes\n' +
    'Anodized Wrist Rest,mechanical-keyboards,WRIST-ALU-65,1290.00,25,CNC aluminum rest,size=65%;finish=Graphite',
)
const isImporting = ref(false)
const isExporting = ref(false)
// The studio rebuilds this panel after an import, so the newest job comes from the list
const lastJob = ref<ProductImportJob | null>(props.jobs[0] ?? null)
const errorMessage = ref<string | null>(null)

const POLL_EVERY_MS = 1500
let isUnmounted = false

function isRunning(job: ProductImportJob): boolean {
  return job.status === 'pending' || job.status === 'running'
}

/** Follows a background import until it finishes, then lets the studio reload. */
async function followJob(job: ProductImportJob): Promise<void> {
  lastJob.value = job
  while (isRunning(lastJob.value)) {
    await new Promise((resolve) => setTimeout(resolve, POLL_EVERY_MS))
    if (isUnmounted) return
    const jobs = await getContainer().catalogRepository.listSellerImportJobs()
    if (isUnmounted) return
    const latest = jobs.find((j) => j.id === job.id)
    if (!latest) return
    lastJob.value = latest
  }
  emit('imported')
}

onMounted(async () => {
  if (!lastJob.value || !isRunning(lastJob.value)) return
  isImporting.value = true
  try {
    await followJob(lastJob.value)
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Could not check the import.')
  } finally {
    isImporting.value = false
  }
})

onUnmounted(() => {
  isUnmounted = true
})

async function handleImportPaste(): Promise<void> {
  if (!csvText.value.trim()) return
  isImporting.value = true
  errorMessage.value = null
  try {
    const { catalogRepository } = getContainer()
    const job = await catalogRepository.importSellerCsv({
      filename: 'studio-paste.csv',
      csvText: csvText.value,
    })
    await followJob(job)
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('CSV import failed.')
  } finally {
    isImporting.value = false
  }
}

async function handleFileChange(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  isImporting.value = true
  errorMessage.value = null
  try {
    const { catalogRepository } = getContainer()
    await followJob(await catalogRepository.importSellerCsv({ file }))
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('CSV file import failed.')
  } finally {
    isImporting.value = false
    input.value = ''
  }
}

async function downloadCsv(path: string, filename: string): Promise<void> {
  isExporting.value = true
  errorMessage.value = null
  try {
    const { tokenStorage } = getContainer()
    const baseUrl = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
    const token = tokenStorage.getAccessToken()
    const res = await fetch(`${baseUrl}${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error(t('Export failed ({status})', { status: res.status }))
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  } catch (err) {
    errorMessage.value = err instanceof Error ? tMessage(err.message) : t('Export failed.')
  } finally {
    isExporting.value = false
  }
}
</script>

<template>
  <BaseCard>
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-base font-bold text-ink-primary">
            {{ t('Bulk CSV Catalog Import & Streaming Exports') }}
          </h2>
          <p class="text-xs text-ink-secondary">
            {{ t('Validate & import up to 200 SKUs per CSV batch with row-level error reports, or stream CSV exports.') }}
          </p>
        </div>
        <div class="flex flex-wrap gap-2">
          <BaseButton
            variant="secondary"
            size="sm"
            :loading="isExporting"
            @click="downloadCsv('/catalog/seller/exports/products.csv', 'seller-products.csv')"
          >
            {{ t('Export Products CSV') }}
          </BaseButton>
          <BaseButton
            variant="secondary"
            size="sm"
            :loading="isExporting"
            @click="downloadCsv('/orders/seller/exports/sub-orders.csv', 'seller-sub-orders.csv')"
          >
            {{ t('Export Shipments CSV') }}
          </BaseButton>
        </div>
      </div>
    </template>

    <div class="flex flex-col gap-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <label for="seller-csv-paste" class="text-xs font-semibold text-ink-primary">
          {{ t('Paste CSV Rows or Upload .csv File') }}
        </label>
        <input
          type="file"
          accept=".csv,text/csv"
          class="text-xs text-ink-secondary file:mr-2 file:rounded-control file:border file:border-line-subtle file:bg-surface-subtle file:px-3 file:py-1 file:text-xs file:font-semibold file:text-ink-primary"
          @change="handleFileChange"
        />
      </div>

      <textarea
        id="seller-csv-paste"
        v-model="csvText"
        rows="3"
        class="w-full rounded-control border border-line-subtle bg-surface-base p-2.5 font-mono text-xs text-ink-primary focus:border-brand-600 focus:outline-none"
      />

      <div class="flex items-center justify-between">
        <span class="text-[11px] text-ink-muted">
          {{ t('Columns: name, category_slug, sku_code, price_thb, initial_stock, description, attributes') }}
        </span>
        <BaseButton size="sm" :loading="isImporting" @click="handleImportPaste">
          {{ t('Run CSV Import') }}
        </BaseButton>
      </div>

      <div
        v-if="errorMessage"
        role="alert"
        class="rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
      >
        {{ errorMessage }}
      </div>

      <div
        v-if="lastJob"
        class="rounded-control border border-line-subtle bg-surface-subtle p-3 text-xs"
      >
        <div class="flex items-center justify-between">
          <span class="font-bold text-ink-primary">{{ t('Last Job: {filename}', { filename: lastJob.filename }) }}</span>
          <BaseBadge v-if="isRunning(lastJob)" variant="neutral">
            {{ t('Importing {doneCount} of {totalRows}', { doneCount: lastJob.importedCount + lastJob.failedCount, totalRows: lastJob.totalRows }) }}
          </BaseBadge>
          <BaseBadge v-else :variant="lastJob.failedCount === 0 ? 'success' : 'warning'">
            {{ t('{importedCount} imported / {failedCount} failed', { importedCount: lastJob.importedCount, failedCount: lastJob.failedCount }) }}
          </BaseBadge>
        </div>
        <ul v-if="lastJob.rowErrors.length > 0" class="mt-2 list-disc pl-4 text-status-danger-fg">
          <li v-for="e in lastJob.rowErrors" :key="`${e.rowNumber}-${e.skuCode}`">
            {{ t('Row {rowNumber} ({skuCode}): {error}', { rowNumber: e.rowNumber, skuCode: e.skuCode || t('no SKU'), error: tMessage(e.error) }) }}
          </li>
        </ul>
      </div>

      <div v-if="props.jobs.length > 0" class="border-t border-line-subtle pt-3">
        <h3 class="mb-2 text-xs font-bold uppercase tracking-wide text-ink-secondary">
          {{ t('Recent Import Jobs ({count})', { count: props.jobs.length }) }}
        </h3>
        <ul class="divide-y divide-line-subtle text-xs">
          <li
            v-for="j in props.jobs.slice(0, 4)"
            :key="j.id"
            class="flex items-center justify-between py-1.5"
          >
            <span class="font-mono text-ink-primary">{{ j.filename }}</span>
            <span class="text-ink-secondary">
              {{ t('{importedCount}/{totalRows} ok ({status})', { importedCount: j.importedCount, totalRows: j.totalRows, status: tLabel(j.status) }) }}
            </span>
          </li>
        </ul>
      </div>
    </div>
  </BaseCard>
</template>
