import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { expect, it } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import type { ProductReviewsOverview } from '../../domain/entities/review'
import type { ReviewRepository } from '../../domain/repositories/review-repository'
import ProductReviewsSection from './ProductReviewsSection.vue'

it('says there are no reviews only after the server said so, for every product', async () => {
  let answer!: (overview: ProductReviewsOverview) => void
  setActivePinia(createPinia())
  setContainerForTests(
    createAppDependencies({
      reviewRepository: {
        listProductReviews: () =>
          new Promise<ProductReviewsOverview>((resolve) => (answer = resolve)),
      } as unknown as ReviewRepository,
    }),
  )
  const section = mount(ProductReviewsSection, { props: { productId: 'p-1' } })

  for (const productId of ['p-1', 'p-2']) {
    await section.setProps({ productId })
    await flushPromises()
    expect(section.get('[role="status"]').text()).toBe('Loading reviews...')
    expect(section.text()).not.toContain('No verified reviews yet.')

    answer({ averageRating: 0, reviewCount: 0, reviews: [] } as unknown as ProductReviewsOverview)
    await flushPromises()
    expect(section.find('[role="status"]').exists()).toBe(false)
    expect(section.text()).toContain('No verified reviews yet.')
  }
})
