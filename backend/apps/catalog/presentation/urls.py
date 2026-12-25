"""URL routing for /api/v1/catalog/."""

from django.urls import path

from apps.catalog.presentation.views import (
    AdminCreateCategoryAPIView,
    AdminCreateFlashSaleAPIView,
    BuyerWishlistItemAPIView,
    BuyerWishlistListAPIView,
    PublicActiveFlashSalesAPIView,
    PublicCatalogAutocompleteAPIView,
    PublicCatalogFacetsAPIView,
    PublicCategoryListAPIView,
    PublicProductCursorListAPIView,
    PublicProductDetailAPIView,
    PublicProductListAPIView,
    SellerCatalogCsvExportAPIView,
    SellerCsvImportListCreateAPIView,
    SellerProductEditAPIView,
    SellerProductImageDeleteAPIView,
    SellerProductImageUploadAPIView,
    SellerProductListCreateAPIView,
    SellerProductStatusAPIView,
)

urlpatterns = [
    path("categories/", PublicCategoryListAPIView.as_view(), name="catalog-categories"),
    path("facets/", PublicCatalogFacetsAPIView.as_view(), name="catalog-facets"),
    path(
        "autocomplete/",
        PublicCatalogAutocompleteAPIView.as_view(),
        name="catalog-autocomplete",
    ),
    path("wishlist/", BuyerWishlistListAPIView.as_view(), name="catalog-wishlist-list"),
    path(
        "wishlist/<uuid:product_id>/",
        BuyerWishlistItemAPIView.as_view(),
        name="catalog-wishlist-item",
    ),
    path(
        "admin/categories/",
        AdminCreateCategoryAPIView.as_view(),
        name="catalog-admin-create-category",
    ),
    path("products/", PublicProductListAPIView.as_view(), name="catalog-products"),
    path(
        "products/cursor/",
        PublicProductCursorListAPIView.as_view(),
        name="catalog-products-cursor",
    ),
    path(
        "products/<slug:slug>/",
        PublicProductDetailAPIView.as_view(),
        name="catalog-product-detail",
    ),
    path(
        "seller/products/",
        SellerProductListCreateAPIView.as_view(),
        name="catalog-seller-products",
    ),
    path(
        "seller/products/<uuid:product_id>/",
        SellerProductEditAPIView.as_view(),
        name="catalog-seller-product-edit",
    ),
    path(
        "seller/products/<uuid:product_id>/status/",
        SellerProductStatusAPIView.as_view(),
        name="catalog-seller-product-status",
    ),
    path(
        "seller/products/<uuid:product_id>/images/",
        SellerProductImageUploadAPIView.as_view(),
        name="catalog-seller-product-image-upload",
    ),
    path(
        "seller/products/<uuid:product_id>/images/<uuid:image_id>/",
        SellerProductImageDeleteAPIView.as_view(),
        name="catalog-seller-product-image-delete",
    ),
    path(
        "seller/imports/",
        SellerCsvImportListCreateAPIView.as_view(),
        name="catalog-seller-csv-imports",
    ),
    path(
        "seller/exports/products.csv",
        SellerCatalogCsvExportAPIView.as_view(),
        name="catalog-seller-csv-export",
    ),
    path(
        "flash-sales/active/",
        PublicActiveFlashSalesAPIView.as_view(),
        name="catalog-flash-sales-active",
    ),
    path(
        "admin/flash-sales/",
        AdminCreateFlashSaleAPIView.as_view(),
        name="catalog-admin-flash-sales",
    ),
]
