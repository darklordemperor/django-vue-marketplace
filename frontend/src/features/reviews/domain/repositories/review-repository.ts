import type {
  CreateReviewInput,
  ProductReview,
  ProductReviewsOverview,
} from '../entities/review'

export interface ReviewRepository {
  listProductReviews(productId: string): Promise<ProductReviewsOverview>
  createProductReview(input: CreateReviewInput): Promise<ProductReview>
}
