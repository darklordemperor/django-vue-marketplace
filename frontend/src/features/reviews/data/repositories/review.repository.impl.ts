import type { HttpClient } from '@/core/http/http-client'
import type {
  CreateReviewInput,
  ProductReview,
  ProductReviewsOverview,
} from '../../domain/entities/review'
import type { ReviewRepository } from '../../domain/repositories/review-repository'

interface ProductReviewResponseDto {
  id: string
  product_id: string
  buyer_user_id: string
  buyer_name: string
  sub_order_id: string
  rating: number
  title: string
  comment: string
  created_at: string
}

interface ProductReviewsOverviewDto {
  product_id: string
  average_rating: number
  review_count: number
  reviews: ProductReviewResponseDto[]
}

function toReview(dto: ProductReviewResponseDto): ProductReview {
  return {
    id: dto.id,
    productId: dto.product_id,
    buyerUserId: dto.buyer_user_id,
    buyerName: dto.buyer_name,
    subOrderId: dto.sub_order_id,
    rating: dto.rating,
    title: dto.title,
    comment: dto.comment,
    createdAt: dto.created_at,
  }
}

export class ReviewRepositoryImpl implements ReviewRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async listProductReviews(productId: string): Promise<ProductReviewsOverview> {
    const dto = await this.http.request<ProductReviewsOverviewDto>(
      `/reviews/products/${productId}/`,
      { skipAuth: true },
    )
    return {
      productId: dto.product_id,
      averageRating: dto.average_rating,
      reviewCount: dto.review_count,
      reviews: dto.reviews.map(toReview),
    }
  }

  async createProductReview(input: CreateReviewInput): Promise<ProductReview> {
    const dto = await this.http.request<ProductReviewResponseDto>(
      `/reviews/products/${input.productId}/`,
      {
        method: 'POST',
        body: {
          rating: input.rating,
          title: input.title,
          comment: input.comment,
        },
      },
    )
    return toReview(dto)
  }
}
