<script setup lang="ts">
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseSkeleton from '@/core/design-system/BaseSkeleton.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import SkeletonStatCards from '@/core/design-system/SkeletonStatCards.vue'
import { t } from '@/core/i18n'
</script>

<template>
  <SkeletonRegion :label="t('Loading the control center...')">
    <SkeletonStatCards />
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <BaseCard v-for="panel in 2" :key="panel">
        <template #header>
          <BaseSkeleton class="h-5 w-56" />
        </template>
        <SkeletonRows :rows="3" />
      </BaseCard>
    </div>
  </SkeletonRegion>
</template>
