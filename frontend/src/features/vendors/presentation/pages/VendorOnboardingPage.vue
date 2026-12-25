<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { t, tLabel, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { VendorStore } from '../../domain/entities/vendor'

const authStore = useAuthStore()
const router = useRouter()

const myStore = ref<VendorStore | null>(null)
const storeName = ref('')
const slug = ref('')
const description = ref('')
const isLoading = ref(true)
const isSubmitting = ref(false)
const errorMessage = ref<string | null>(null)

async function loadMyStore(): Promise<void> {
  isLoading.value = true
  try {
    const { vendorRepository } = getContainer()
    myStore.value = await vendorRepository.getMyStore()
  } finally {
    isLoading.value = false
  }
}

async function handleSubmit(): Promise<void> {
  isSubmitting.value = true
  errorMessage.value = null
  try {
    const { applyVendorStoreUseCase } = getContainer()
    myStore.value = await applyVendorStoreUseCase.execute({
      storeName: storeName.value,
      slug: slug.value,
      description: description.value,
    })
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Unable to submit application.')
  } finally {
    isSubmitting.value = false
  }
}

async function refreshAccountAndEnterStudio(): Promise<void> {
  const { authRepository } = getContainer()
  authStore.currentUser = await authRepository.getCurrentUser()
  await router.push('/seller')
}

onMounted(loadMyStore)
</script>

<template>
  <div class="mx-auto max-w-2xl py-6">
    <BaseCard>
      <template #header>
        <h1 class="text-xl font-bold text-ink-primary">{{ t('Seller Storefront Onboarding') }}</h1>
        <p class="mt-1 text-sm text-ink-secondary">
          {{ t('Apply to publish multi-variant JSONB SKU products and manage stock ledgers.') }}
        </p>
      </template>

      <div v-if="isLoading" class="py-8 text-center text-sm text-ink-secondary">
        {{ t('Checking vendor store status...') }}
      </div>

      <div v-else-if="myStore" class="flex flex-col gap-4">
        <div class="flex items-center justify-between">
          <h2 class="text-lg font-bold text-ink-primary">{{ myStore.storeName }}</h2>
          <BaseBadge
            :variant="
              myStore.status === 'approved'
                ? 'success'
                : myStore.status === 'pending'
                  ? 'warning'
                  : 'danger'
            "
          >
            {{ tLabel(myStore.status) }}
          </BaseBadge>
        </div>

        <p class="text-sm text-ink-secondary">
          {{ t('Store slug:') }} <code>{{ myStore.slug }}</code>
        </p>
        <p v-if="myStore.description" class="text-sm text-ink-secondary">
          {{ myStore.description }}
        </p>

        <div
          v-if="myStore.status === 'pending'"
          class="rounded-control bg-status-warning-bg p-4 text-sm text-status-warning-fg"
        >
          {{ t('Your store application is awaiting Platform Admin review. Once approved, your role upgrades to') }} <strong>{{ t('seller') }}</strong> {{ t('automatically.') }}
        </div>

        <div
          v-else-if="myStore.status === 'suspended'"
          class="rounded-control bg-status-danger-bg p-4 text-sm text-status-danger-fg"
        >
          {{ t('Store suspended: {reason}', { reason: myStore.rejectionReason || t('Contact platform support.') }) }}
        </div>

        <div v-else class="pt-2">
          <BaseButton @click="refreshAccountAndEnterStudio">{{ t('Open Seller Studio') }}</BaseButton>
        </div>
      </div>

      <form v-else class="flex flex-col gap-4" @submit.prevent="handleSubmit">
        <div
          v-if="errorMessage"
          role="alert"
          class="rounded-control bg-status-danger-bg px-4 py-3 text-sm font-medium text-status-danger-fg"
        >
          {{ errorMessage }}
        </div>

        <BaseInput
          id="vendor-store-name"
          v-model="storeName"
          :label="t('Store display name')"
          placeholder="Bangkok Audio Lab"
          required
        />

        <BaseInput
          id="vendor-store-slug"
          v-model="slug"
          :label="t('Custom URL slug (optional)')"
          placeholder="bangkok-audio-lab"
        />

        <div class="flex flex-col gap-1.5">
          <label for="vendor-store-desc" class="text-sm font-medium text-ink-primary">
            {{ t('Store description') }}
          </label>
          <textarea
            id="vendor-store-desc"
            v-model="description"
            rows="3"
            :placeholder="t('Describe what your store specializes in...')"
            class="rounded-control border border-line-strong bg-surface-card px-3.5 py-2.5 text-sm text-ink-primary"
          />
        </div>

        <BaseButton type="submit" :loading="isSubmitting">{{ t('Submit Seller Application') }}</BaseButton>
      </form>
    </BaseCard>
  </div>
</template>
