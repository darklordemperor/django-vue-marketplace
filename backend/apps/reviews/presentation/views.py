"""DRF APIViews for product reviews."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reviews.application.dto import CreateProductReviewCommand
from apps.reviews.container import ReviewsContainer
from apps.reviews.presentation.serializers import (
    CreateProductReviewRequestSerializer,
    ProductReviewResponseSerializer,
    ProductReviewsOverviewResponseSerializer,
)


class ProductReviewsAPIView(APIView):
    """GET/POST /api/v1/reviews/products/<product_id>/ — List or create verified review."""

    def get_permissions(self) -> list[object]:
        if self.request.method == "GET":
            return [AllowAny()]
        return [IsAuthenticated()]

    @extend_schema(
        tags=["Reviews"],
        summary="List verified buyer reviews and average star rating for a product",
        responses={200: ProductReviewsOverviewResponseSerializer},
    )
    def get(self, request: Request, product_id: UUID) -> Response:
        overview = ReviewsContainer.list_product_reviews_query().execute(product_id)
        return Response(
            ProductReviewsOverviewResponseSerializer(overview).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Reviews"],
        summary="Submit a verified buyer review (requires a DELIVERED sub-order)",
        request=CreateProductReviewRequestSerializer,
        responses={201: ProductReviewResponseSerializer},
    )
    def post(self, request: Request, product_id: UUID) -> Response:
        serializer = CreateProductReviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = CreateProductReviewCommand(
            buyer_user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            rating=serializer.validated_data["rating"],
            title=serializer.validated_data["title"],
            comment=serializer.validated_data["comment"],
        )
        created = ReviewsContainer.create_product_review_use_case().execute(cmd)
        return Response(
            ProductReviewResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )
