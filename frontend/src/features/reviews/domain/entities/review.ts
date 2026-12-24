export interface ProductReview {
  readonly id: string
  readonly productId: string
  readonly buyerUserId: string
  readonly buyerName: string
  readonly subOrderId: string
  readonly rating: number
  readonly title: string
  readonly comment: string
  readonly createdAt: string
}

export interface ProductReviewsOverview {
  readonly productId: string
  readonly averageRating: number
  readonly reviewCount: number
  readonly reviews: readonly ProductReview[]
}

export interface CreateReviewInput {
  readonly productId: string
  readonly rating: number
  readonly title: string
  readonly comment: string
}
