<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import BaseBadge from '@/core/design-system/BaseBadge.vue'
import BaseButton from '@/core/design-system/BaseButton.vue'
import BaseCard from '@/core/design-system/BaseCard.vue'
import BaseInput from '@/core/design-system/BaseInput.vue'
import SkeletonRegion from '@/core/design-system/SkeletonRegion.vue'
import SkeletonRows from '@/core/design-system/SkeletonRows.vue'
import StarRating from '@/core/design-system/StarRating.vue'
import { getContainer } from '@/core/di/container'
import { AppError } from '@/core/error/app-error'
import { formatDate, t, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { ProductReviewsOverview } from '../../domain/entities/review'

const props = defineProps<{
  productId: string
}>()

const authStore = useAuthStore()

const overview = ref<ProductReviewsOverview | null>(null)
const isLoading = ref(true)
const rating = ref(5)
const title = ref('')
const comment = ref('')
const isSubmitting = ref(false)
const errorMessage = ref<string | null>(null)
const successMessage = ref<string | null>(null)

async function loadReviews(): Promise<void> {
  try {
    const { reviewRepository } = getContainer()
    overview.value = await reviewRepository.listProductReviews(props.productId)
  } catch {
    overview.value = null
  } finally {
    isLoading.value = false
  }
}

async function handleSubmitReview(): Promise<void> {
  isSubmitting.value = true
  errorMessage.value = null
  successMessage.value = null
  try {
    const { reviewRepository } = getContainer()
    await reviewRepository.createProductReview({
      productId: props.productId,
      rating: rating.value,
      title: title.value,
      comment: comment.value,
    })
    title.value = ''
    comment.value = ''
    rating.value = 5
    successMessage.value = t('Thank you! Your verified buyer review has been published.')
    await loadReviews()
  } catch (err) {
    errorMessage.value = err instanceof AppError ? tMessage(err.message) : t('Unable to submit review.')
  } finally {
    isSubmitting.value = false
  }
}

watch(
  () => props.productId,
  () => {
    isLoading.value = true
    void loadReviews()
  },
)
onMounted(loadReviews)
</script>

<template>
  <BaseCard>
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-3">
          <h2 class="text-base font-bold text-ink-primary">{{ t('Verified Buyer Reviews') }}</h2>
          <BaseBadge v-if="overview && overview.reviewCount > 0" variant="brand">
            {{ overview.averageRating.toFixed(1) }} / 5 ({{ overview.reviewCount }})
          </BaseBadge>
        </div>
        <StarRating
          v-if="overview && overview.reviewCount > 0"
          :model-value="overview.averageRating"
          readonly
        />
      </div>
    </template>

    <div class="flex flex-col gap-5">
      <form
        v-if="authStore.isAuthenticated"
        class="flex flex-col gap-3 rounded-control border border-line-subtle bg-surface-muted p-4"
        @submit.prevent="handleSubmitReview"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-sm font-semibold text-ink-primary">{{ t('Write a Verified Review') }}</span>
          <StarRating v-model="rating" :label="t('Your star rating')" />
        </div>

        <div
          v-if="errorMessage"
          role="alert"
          class="rounded-control bg-status-danger-bg px-3 py-2 text-xs font-medium text-status-danger-fg"
        >
          {{ errorMessage }}
        </div>
        <div
          v-if="successMessage"
          class="rounded-control bg-status-success-bg px-3 py-2 text-xs font-medium text-status-success-fg"
        >
          {{ successMessage }}
        </div>

        <BaseInput
          id="review-title"
          v-model="title"
          :label="t('Headline')"
          :placeholder="t('Solid build quality & fast delivery')"
          required
        />

        <div class="flex flex-col gap-1">
          <label for="review-comment" class="text-sm font-medium text-ink-primary">
            {{ t('Review details') }}
          </label>
          <textarea
            id="review-comment"
            v-model="comment"
            rows="2"
            required
            :placeholder="t('Share your experience with this product (requires a delivered order)...')"
            class="rounded-control border border-line-strong bg-surface-card px-3 py-2 text-sm text-ink-primary"
          />
        </div>

        <div>
          <BaseButton type="submit" size="sm" :loading="isSubmitting">
            {{ t('Publish Verified Review') }}
          </BaseButton>
        </div>
      </form>

      <SkeletonRegion v-if="isLoading" :label="t('Loading reviews...')">
        <SkeletonRows :rows="3" />
      </SkeletonRegion>

      <div v-else-if="!overview || overview.reviews.length === 0" class="py-4 text-sm text-ink-secondary">
        {{ t('No verified reviews yet. Buyers with a delivered shipment can leave the first review.') }}
      </div>

      <ul v-else class="divide-y divide-line-subtle">
        <li v-for="rev in overview.reviews" :key="rev.id" class="flex flex-col gap-1.5 py-3.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <span class="text-sm font-bold text-ink-primary">{{ rev.title }}</span>
              <BaseBadge variant="success">{{ t('Verified Purchase') }}</BaseBadge>
            </div>
            <StarRating :model-value="rev.rating" readonly />
          </div>
          <p class="text-sm text-ink-secondary">{{ rev.comment }}</p>
          <span class="text-xs text-ink-muted">
            {{ t('By {buyerName} · {date}', { buyerName: rev.buyerName, date: formatDate(rev.createdAt) }) }}
          </span>
        </li>
      </ul>
    </div>
  </BaseCard>
</template>
