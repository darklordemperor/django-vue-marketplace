"""URL routing for /api/v1/reviews/."""

from django.urls import path

from apps.reviews.presentation.views import ProductReviewsAPIView

urlpatterns = [
    path(
        "products/<uuid:product_id>/",
        ProductReviewsAPIView.as_view(),
        name="product-reviews",
    ),
]
