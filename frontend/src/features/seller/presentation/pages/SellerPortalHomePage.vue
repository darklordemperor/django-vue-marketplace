<script setup lang="ts">
import { onMounted, ref } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import { getContainer } from '@/core/di/container'
import { formatSatangToThb } from '@/core/format/money'
import { t, tLabel } from '@/core/i18n'
import type {
  Category,
  ProductDetail,
  ProductImportJob,
  ProductStatus,
} from '@/features/catalog/domain/entities/catalog'
import type { StockItem } from '@/features/inventory/domain/entities/inventory'
import type {
  DisputeTicket,
  Page,
  SellerAnalytics,
  SellerSubOrder,
} from '@/features/orders/domain/entities/order'
import type { SellerWalletSummary } from '@/features/payouts/domain/entities/payout'
import SellerAnalyticsCards from '../components/SellerAnalyticsCards.vue'
import SellerCsvToolsPanel from '../components/SellerCsvToolsPanel.vue'
import SellerDisputesPanel from '../components/SellerDisputesPanel.vue'
import SellerInventoryLedger from '../components/SellerInventoryLedger.vue'
import SellerProductBuilder from '../components/SellerProductBuilder.vue'
import SellerProductEditor from '../components/SellerProductEditor.vue'
import SellerSubOrdersPanel from '../components/SellerSubOrdersPanel.vue'
import SellerWalletPanel from '../components/SellerWalletPanel.vue'

const categories = ref<readonly Category[]>([])
const products = ref<readonly ProductDetail[]>([])
const stockItems = ref<readonly StockItem[]>([])
const subOrders = ref<Page<SellerSubOrder> | null>(null)
const analytics = ref<SellerAnalytics | null>(null)
const wallet = ref<SellerWalletSummary | null>(null)
const importJobs = ref<readonly ProductImportJob[]>([])
const disputes = ref<readonly DisputeTicket[]>([])
const editingProductId = ref<string | null>(null)
const isLoading = ref(true)

async function reloadStudio(): Promise<void> {
  isLoading.value = true
  try {
    const { catalogRepository, inventoryRepository, orderRepository, payoutRepository } =
      getContainer()
    const [cats, prods, stocks, subs, kpis, wal, jobs, disps] = await Promise.all([
      catalogRepository.listCategories(),
      catalogRepository.listSellerProducts(),
      inventoryRepository.listSellerStockItems(),
      orderRepository.listSellerSubOrders(subOrders.value?.page),
      orderRepository.getSellerAnalytics(),
      payoutRepository.getSellerWallet().catch(() => null),
      catalogRepository.listSellerImportJobs().catch(() => []),
      orderRepository.listSellerDisputes().catch(() => []),
    ])
    categories.value = cats
    products.value = prods
    stockItems.value = stocks
    subOrders.value = subs
    analytics.value = kpis
    wallet.value = wal
    importJobs.value = jobs
    disputes.value = disps
  } finally {
    isLoading.value = false
  }
}

async function loadSubOrdersPage(page: number): Promise<void> {
  subOrders.value = await getContainer().orderRepository.listSellerSubOrders(page)
}

async function toggleStatus(product: ProductDetail, next: ProductStatus): Promise<void> {
  const { updateSellerProductStatusUseCase } = getContainer()
  await updateSellerProductStatusUseCase.execute(product.id, next)
  await reloadStudio()
}

async function finishEditing(): Promise<void> {
  editingProductId.value = null
  await reloadStudio()
}

onMounted(reloadStudio)
</script>

<template>
  <div class="flex flex-col gap-6">
    <div>
      <h1 class="text-2xl font-bold text-ink-primary">
        {{ t('Seller Catalog, Inventory & Fulfillment Studio') }}
      </h1>
      <p class="mt-1 text-sm text-ink-secondary">
        {{ t('Tenant-isolated workspace: monitor PostgreSQL 18 aggregated revenue KPIs, manage JSONB SKU products, row-locked stock ledgers, and shipments.') }}
      </p>
    </div>

    <div v-if="isLoading" class="py-8 text-sm text-ink-secondary">{{ t('Loading Seller Studio...') }}</div>

    <template v-else>
      <SellerAnalyticsCards v-if="analytics" :analytics="analytics" />

      <SellerWalletPanel v-if="wallet" :wallet="wallet" @updated="reloadStudio" />

      <SellerSubOrdersPanel
        v-if="subOrders"
        :sub-orders="subOrders"
        @updated="reloadStudio"
        @change-page="loadSubOrdersPage"
      />

      <SellerDisputesPanel :disputes="disputes" @updated="reloadStudio" />

      <SellerCsvToolsPanel :jobs="importJobs" @imported="reloadStudio" />

      <SellerProductBuilder :categories="categories" @created="reloadStudio" />

      <BaseCard>
        <template #header>
          <h2 class="text-base font-bold text-ink-primary">
            {{ t('Your Store Products ({count})', { count: products.length }) }}
          </h2>
        </template>

        <div v-if="products.length === 0" class="py-4 text-sm text-ink-secondary">
          {{ t('You have not created any products yet.') }}
        </div>

        <ul v-else class="divide-y divide-line-subtle text-sm">
          <li
            v-for="prod in products"
            :key="prod.id"
            class="flex flex-col gap-3 py-3"
          >
            <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <div class="flex items-center gap-2">
                  <span class="font-bold text-ink-primary">{{ prod.name }}</span>
                  <BaseBadge :variant="prod.status === 'active' ? 'success' : 'neutral'">
                    {{ tLabel(prod.status) }}
                  </BaseBadge>
                </div>
                <span class="text-xs text-ink-muted">
                  {{ t('{categoryName} • From {amount} • {count} SKUs', { categoryName: prod.categoryName, amount: formatSatangToThb(prod.minPriceSatang), count: prod.skus.length }) }}
                </span>
              </div>

              <div class="flex gap-2">
                <BaseButton
                  v-if="editingProductId !== prod.id"
                  variant="secondary"
                  size="sm"
                  @click="editingProductId = prod.id"
                >
                  {{ t('Edit') }}
                </BaseButton>
                <BaseButton
                  v-if="prod.status !== 'active'"
                  size="sm"
                  @click="toggleStatus(prod, 'active')"
                >
                  {{ t('Publish') }}
                </BaseButton>
                <BaseButton
                  v-if="prod.status === 'active'"
                  variant="secondary"
                  size="sm"
                  @click="toggleStatus(prod, 'archived')"
                >
                  {{ t('Archive') }}
                </BaseButton>
              </div>
            </div>

            <SellerProductEditor
              v-if="editingProductId === prod.id"
              :product="prod"
              :categories="categories"
              @saved="finishEditing"
              @cancel="editingProductId = null"
              @reload="reloadStudio"
            />
          </li>
        </ul>
      </BaseCard>

      <SellerInventoryLedger :items="stockItems" @adjusted="reloadStudio" />
    </template>
  </div>
</template>
