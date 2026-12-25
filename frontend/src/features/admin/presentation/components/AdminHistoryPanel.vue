<script setup lang="ts">
import { onMounted, ref } from 'vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BasePagination from '@/core/design-system/BasePagination.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import { getContainer } from '@/core/di/container'
import { formatSatangToThb } from '@/core/format/money'
import { formatDateTime, t, tLabel } from '@/core/i18n'
import type { AuditPage } from '@/features/audit/domain/entities/audit'

const history = ref<AuditPage | null>(null)
const hasFailed = ref(false)

async function load(page = 1): Promise<void> {
  try {
    history.value = await getContainer().auditRepository.listEntries(page)
    hasFailed.value = false
  } catch {
    hasFailed.value = true
  }
}

onMounted(() => load())

defineExpose({ load })
</script>

<template>
  <BaseCard>
    <template #header>
      <h2 class="text-base font-bold text-ink-primary">{{ t('Admin History') }}</h2>
      <p class="mt-1 text-xs text-ink-muted">
        {{ t('Every admin action is written down here and cannot be changed or deleted.') }}
      </p>
    </template>

    <p v-if="hasFailed" role="alert" class="py-4 text-sm text-status-danger-fg">
      {{ t('Unable to load the history.') }}
    </p>
    <p v-else-if="history?.items.length === 0" class="py-4 text-sm text-ink-secondary">
      {{ t('No admin actions yet.') }}
    </p>

    <div v-else-if="history" class="flex flex-col gap-4">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-sm">
          <thead class="border-b border-line-subtle text-xs text-ink-muted uppercase">
            <tr>
              <th class="py-2.5 pr-4">{{ t('When') }}</th>
              <th class="py-2.5 pr-4">{{ t('Who') }}</th>
              <th class="py-2.5 pr-4">{{ t('Action') }}</th>
              <th class="py-2.5">{{ t('Details') }}</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-line-subtle">
            <tr v-for="entry in history.items" :key="entry.id">
              <td class="py-3 pr-4 whitespace-nowrap text-ink-secondary">
                {{ formatDateTime(entry.createdAt) }}
              </td>
              <td class="py-3 pr-4 text-ink-secondary">{{ entry.actorEmail }}</td>
              <td class="py-3 pr-4 font-medium text-ink-primary first-letter:uppercase">
                {{ tLabel(entry.action) }}
              </td>
              <td class="py-3 text-ink-primary">
                {{ entry.targetLabel }}
                <span v-if="entry.amountSatang !== null" class="font-semibold">
                  {{ formatSatangToThb(entry.amountSatang) }}
                </span>
                <span v-if="entry.note" class="block text-xs text-ink-muted">{{ entry.note }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <BasePagination
        :page="history.page"
        :total-pages="history.totalPages"
        :total-count="history.totalCount"
        :item-label="t('actions')"
        @change="load"
      />
    </div>

    <SkeletonRegion v-else :label="t('Loading the history...')">
      <SkeletonRows />
    </SkeletonRegion>
  </BaseCard>
</template>
