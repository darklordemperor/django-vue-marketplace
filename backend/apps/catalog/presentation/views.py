"""DRF APIViews for public catalog browsing, admin categories, and seller products."""

import csv
import io
from collections.abc import Iterator
from uuid import UUID

from django.http import StreamingHttpResponse
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import IsPlatformAdmin, IsSeller
from apps.audit.domain.entities import AuditAction, AuditSubject
from apps.audit.presentation.audited import run_audited
from apps.catalog.application.dto import (
    CreateCategoryCommand,
    CreateSellerProductCommand,
    CreateSkuInput,
    DeleteProductImageCommand,
    EditProductCommand,
    UpdateProductStatusCommand,
    UploadProductImageCommand,
)
from apps.catalog.container import CatalogContainer
from apps.catalog.domain.repositories import ProductFilterCriteria
from apps.catalog.domain.value_objects import ProductStatus
from apps.catalog.presentation.serializers import (
    AutocompleteSuggestionResponseSerializer,
    CatalogFacetsResponseSerializer,
    CategoryResponseSerializer,
    CreateCategoryRequestSerializer,
    CreateFlashSaleCampaignRequestSerializer,
    CreateProductRequestSerializer,
    CursorProductSummaryResponseSerializer,
    EditProductRequestSerializer,
    FlashSaleItemResponseSerializer,
    PagedProductSummaryResponseSerializer,
    ProductDetailResponseSerializer,
    ProductImageResponseSerializer,
    ProductImageUploadRequestSerializer,
    ProductImportJobResponseSerializer,
    SellerCsvImportRequestSerializer,
    UpdateProductStatusRequestSerializer,
    UpsertWishlistRequestSerializer,
    WishlistEntryResponseSerializer,
    WishlistToggleResponseSerializer,
)
from shared_kernel.application.pagination import PageParams
from shared_kernel.domain.exceptions import ValidationDomainError


def _parse_optional_int(raw: str | None, *, field_name: str) -> int | None:
    if raw is None or raw.strip() == "":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationDomainError(f"Query parameter '{field_name}' must be an integer.") from exc


class PublicCategoryListAPIView(APIView):
    """GET /api/v1/catalog/categories/ — List active product categories."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Catalog"],
        summary="List active marketplace categories",
        responses={200: CategoryResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        categories = CatalogContainer.list_active_categories_query().execute()
        return Response(
            CategoryResponseSerializer(categories, many=True).data,
            status=status.HTTP_200_OK,
        )


class AdminCreateCategoryAPIView(APIView):
    """POST /api/v1/catalog/admin/categories/ — Create a new product category."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Catalog"],
        summary="Create a new marketplace category (Admin)",
        request=CreateCategoryRequestSerializer,
        responses={201: CategoryResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CreateCategoryRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = CreateCategoryCommand(
            name=serializer.validated_data["name"],
            slug=serializer.validated_data.get("slug") or None,
            description=serializer.validated_data.get("description", ""),
        )
        created = run_audited(
            request,
            AuditAction.CATEGORY_CREATED,
            lambda: CatalogContainer.create_category_use_case().execute(cmd),
            lambda category: AuditSubject(label=category.name, target_id=category.id),
        )
        return Response(
            CategoryResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class PublicProductListAPIView(APIView):
    """GET /api/v1/catalog/products/ — Search & filter active marketplace products."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        operation_id="catalog_products_list",
        tags=["Catalog"],
        summary="Search and filter active products with pagination",
        parameters=[
            OpenApiParameter(name="q", type=str, required=False),
            OpenApiParameter(name="category", type=str, required=False),
            OpenApiParameter(name="store_id", type=UUID, required=False),
            OpenApiParameter(name="store_slug", type=str, required=False),
            OpenApiParameter(name="min_price_satang", type=int, required=False),
            OpenApiParameter(name="max_price_satang", type=int, required=False),
            OpenApiParameter(
                name="ordering",
                type=str,
                enum=["newest", "price_asc", "price_desc", "name_asc"],
                required=False,
            ),
            OpenApiParameter(name="page", type=int, required=False),
            OpenApiParameter(name="page_size", type=int, required=False),
        ],
        responses={200: PagedProductSummaryResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        raw_store = request.query_params.get("store_id")
        store_uuid: UUID | None = None
        if raw_store:
            try:
                store_uuid = UUID(raw_store)
            except ValueError as exc:
                raise ValidationDomainError("Invalid 'store_id' UUID.") from exc

        page = _parse_optional_int(request.query_params.get("page"), field_name="page") or 1
        page_size = (
            _parse_optional_int(request.query_params.get("page_size"), field_name="page_size")
            or 12
        )
        attr_filters: list[tuple[str, str]] = []
        for param_key, param_val in request.query_params.items():
            if param_key.startswith("attr_") and param_val.strip():
                attr_key = param_key.removeprefix("attr_").strip()
                if attr_key:
                    attr_filters.append((attr_key, param_val.strip()))

        criteria = ProductFilterCriteria(
            search=request.query_params.get("q", ""),
            category_slug=request.query_params.get("category", ""),
            store_id=store_uuid,
            min_price_satang=_parse_optional_int(
                request.query_params.get("min_price_satang"),
                field_name="min_price_satang",
            ),
            max_price_satang=_parse_optional_int(
                request.query_params.get("max_price_satang"),
                field_name="max_price_satang",
            ),
            attributes=tuple(attr_filters),
            ordering=request.query_params.get("ordering", "newest"),
        )
        result = CatalogContainer.search_public_catalog_query().execute(
            criteria=criteria,
            page_params=PageParams(page=page, page_size=page_size),
            store_slug=request.query_params.get("store_slug", ""),
        )
        return Response(
            PagedProductSummaryResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class PublicCatalogFacetsAPIView(APIView):
    """GET /api/v1/catalog/facets/ — Return JSONB SKU attribute facets and price bounds."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Catalog"],
        summary="Get dynamic JSONB attribute facets and min/max price bounds",
        parameters=[OpenApiParameter(name="category", type=str, required=False)],
        responses={200: CatalogFacetsResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        facets = CatalogContainer.get_catalog_facets_query().execute(
            category_slug=request.query_params.get("category", "")
        )
        return Response(
            CatalogFacetsResponseSerializer(facets).data,
            status=status.HTTP_200_OK,
        )


class PublicProductCursorListAPIView(APIView):
    """GET /api/v1/catalog/products/cursor/ — Keyset-paginated catalog using UUIDv7 PKs."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        operation_id="catalog_products_cursor_list",
        tags=["Catalog"],
        summary="Keyset/cursor paginate active products via PostgreSQL 18 UUIDv7 ordering",
        parameters=[
            OpenApiParameter(name="cursor", type=UUID, required=False),
            OpenApiParameter(name="limit", type=int, required=False),
            OpenApiParameter(name="q", type=str, required=False),
            OpenApiParameter(name="category", type=str, required=False),
            OpenApiParameter(name="store_slug", type=str, required=False),
            OpenApiParameter(name="min_price_satang", type=int, required=False),
            OpenApiParameter(name="max_price_satang", type=int, required=False),
        ],
        responses={200: CursorProductSummaryResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        raw_cursor = request.query_params.get("cursor")
        cursor_uuid: UUID | None = None
        if raw_cursor:
            try:
                cursor_uuid = UUID(raw_cursor)
            except ValueError as exc:
                raise ValidationDomainError("Invalid 'cursor' UUIDv7 token.") from exc

        limit = _parse_optional_int(request.query_params.get("limit"), field_name="limit") or 12
        attr_filters: list[tuple[str, str]] = []
        for param_key, param_val in request.query_params.items():
            if param_key.startswith("attr_") and param_val.strip():
                attr_key = param_key.removeprefix("attr_").strip()
                if attr_key:
                    attr_filters.append((attr_key, param_val.strip()))

        criteria = ProductFilterCriteria(
            search=request.query_params.get("q", ""),
            category_slug=request.query_params.get("category", ""),
            min_price_satang=_parse_optional_int(
                request.query_params.get("min_price_satang"),
                field_name="min_price_satang",
            ),
            max_price_satang=_parse_optional_int(
                request.query_params.get("max_price_satang"),
                field_name="max_price_satang",
            ),
            attributes=tuple(attr_filters),
        )
        result = CatalogContainer.search_public_catalog_cursor_query().execute(
            criteria=criteria,
            cursor_id=cursor_uuid,
            limit=limit,
            store_slug=request.query_params.get("store_slug", ""),
        )
        return Response(
            CursorProductSummaryResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class PublicProductDetailAPIView(APIView):
    """GET /api/v1/catalog/products/<slug>/ — Fetch public product detail + JSONB SKUs."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Catalog"],
        summary="Get public product detail with JSONB SKU variants and live stock",
        responses={200: ProductDetailResponseSerializer},
    )
    def get(self, request: Request, slug: str) -> Response:
        detail = CatalogContainer.get_public_product_detail_query().execute(slug)
        return Response(
            ProductDetailResponseSerializer(detail).data,
            status=status.HTTP_200_OK,
        )


class SellerProductListCreateAPIView(APIView):
    """GET/POST /api/v1/catalog/seller/products/ — Seller product & SKU management."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Catalog"],
        summary="List all products owned by the authenticated seller's store",
        responses={200: ProductDetailResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        products = CatalogContainer.list_seller_products_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(
            ProductDetailResponseSerializer(products, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Catalog"],
        summary="Create a product with JSONB SKU variants and initial stock",
        request=CreateProductRequestSerializer,
        responses={201: ProductDetailResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CreateProductRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        sku_inputs = tuple(
            CreateSkuInput(
                sku_code=item["sku_code"],
                price_satang=item["price_satang"],
                initial_stock=item.get("initial_stock", 0),
                attributes=item.get("attributes", {}),
            )
            for item in data["skus"]
        )
        cmd = CreateSellerProductCommand(
            actor_user_id=UUID(str(request.user.pk)),
            category_id=data["category_id"],
            name=data["name"],
            slug=data.get("slug") or None,
            description=data.get("description", ""),
            publish_immediately=data.get("publish_immediately", True),
            skus=sku_inputs,
        )
        created = CatalogContainer.create_seller_product_use_case().execute(cmd)
        return Response(
            ProductDetailResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class SellerProductEditAPIView(APIView):
    """PATCH /api/v1/catalog/seller/products/<product_id>/ — Edit an owned product."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Catalog"],
        summary="Edit name, description, category, and prices of an owned product",
        request=EditProductRequestSerializer,
        responses={200: ProductDetailResponseSerializer},
    )
    def patch(self, request: Request, product_id: UUID) -> Response:
        serializer = EditProductRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        cmd = EditProductCommand(
            actor_user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            expected_version=data["version"],
            name=data.get("name"),
            description=data.get("description"),
            category_id=data.get("category_id"),
            sku_prices=tuple((sku["id"], sku["price_satang"]) for sku in data.get("skus", [])),
        )
        updated = CatalogContainer.edit_product_use_case().execute(cmd)
        return Response(ProductDetailResponseSerializer(updated).data)


class SellerProductStatusAPIView(APIView):
    """PATCH /api/v1/catalog/seller/products/<product_id>/status/ — Publish or archive."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Catalog"],
        summary="Update status (draft/active/archived) of an owned product",
        request=UpdateProductStatusRequestSerializer,
        responses={200: ProductDetailResponseSerializer},
    )
    def patch(self, request: Request, product_id: UUID) -> Response:
        serializer = UpdateProductStatusRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = UpdateProductStatusCommand(
            actor_user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            status=ProductStatus(serializer.validated_data["status"]),
        )
        updated = CatalogContainer.update_product_status_use_case().execute(cmd)
        return Response(
            ProductDetailResponseSerializer(updated).data,
            status=status.HTTP_200_OK,
        )


class SellerProductImageUploadAPIView(APIView):
    """POST /api/v1/catalog/seller/products/<product_id>/images/ — Upload gallery image."""

    permission_classes = [IsAuthenticated, IsSeller]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        tags=["Catalog"],
        summary="Upload a PNG/JPEG/WebP gallery image for an owned product",
        request=ProductImageUploadRequestSerializer,
        responses={201: ProductImageResponseSerializer},
    )
    def post(self, request: Request, product_id: UUID) -> Response:
        serializer = ProductImageUploadRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded = serializer.validated_data["image"]
        raw_bytes = bytes(uploaded.read())
        thumbnail = serializer.validated_data.get("thumbnail")
        cmd = UploadProductImageCommand(
            actor_user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            filename=str(getattr(uploaded, "name", "image.png")),
            raw_bytes=raw_bytes,
            declared_content_type=str(getattr(uploaded, "content_type", "")),
            alt_text=serializer.validated_data.get("alt_text", ""),
            is_primary=bool(serializer.validated_data.get("is_primary", False)),
            thumbnail_bytes=bytes(thumbnail.read()) if thumbnail is not None else None,
        )
        created = CatalogContainer.upload_product_image_use_case().execute(cmd)
        return Response(
            ProductImageResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class SellerProductImageDeleteAPIView(APIView):
    """DELETE /api/v1/catalog/seller/products/<product_id>/images/<image_id>/."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Catalog"],
        summary="Delete a gallery image from an owned product",
        responses={204: None},
    )
    def delete(self, request: Request, product_id: UUID, image_id: UUID) -> Response:
        cmd = DeleteProductImageCommand(
            actor_user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            image_id=image_id,
        )
        CatalogContainer.delete_product_image_use_case().execute(cmd)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PublicCatalogAutocompleteAPIView(APIView):
    """GET /api/v1/catalog/autocomplete/ — Typo-tolerant pg_trgm search suggestions."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Catalog"],
        summary="Typo-tolerant pg_trgm product search autocomplete",
        parameters=[
            OpenApiParameter(name="q", type=str, required=True),
            OpenApiParameter(name="limit", type=int, required=False),
        ],
        responses={200: AutocompleteSuggestionResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        term = request.query_params.get("q", "")
        limit = _parse_optional_int(request.query_params.get("limit"), field_name="limit") or 6
        suggestions = CatalogContainer.autocomplete_catalog_query().execute(
            term=term,
            limit=limit,
        )
        return Response(
            AutocompleteSuggestionResponseSerializer(suggestions, many=True).data,
            status=status.HTTP_200_OK,
        )


class BuyerWishlistListAPIView(APIView):
    """GET /api/v1/catalog/wishlist/ — List authenticated buyer's saved products."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Catalog"],
        summary="List authenticated user's wishlist items",
        responses={200: WishlistEntryResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        entries = CatalogContainer.list_buyer_wishlist_query().execute(UUID(str(request.user.pk)))
        return Response(
            WishlistEntryResponseSerializer(entries, many=True).data,
            status=status.HTTP_200_OK,
        )


class BuyerWishlistItemAPIView(APIView):
    """POST/DELETE /api/v1/catalog/wishlist/<product_id>/ — Save or remove wishlist item."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Catalog"],
        summary="Add product to wishlist or subscribe to back-in-stock alerts",
        request=UpsertWishlistRequestSerializer,
        responses={200: WishlistToggleResponseSerializer},
    )
    def post(self, request: Request, product_id: UUID) -> Response:
        serializer = UpsertWishlistRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wid, pid, notify = CatalogContainer.upsert_wishlist_item_use_case().execute(
            user_id=UUID(str(request.user.pk)),
            product_id=product_id,
            notify_back_in_stock=bool(serializer.validated_data.get("notify_back_in_stock", False)),
        )
        return Response(
            {"id": wid, "product_id": pid, "notify_back_in_stock": notify},
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Catalog"],
        summary="Remove a product from the authenticated user's wishlist",
        responses={204: None},
    )
    def delete(self, request: Request, product_id: UUID) -> Response:
        CatalogContainer.remove_wishlist_item_use_case().execute(
            user_id=UUID(str(request.user.pk)),
            product_id=product_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class SellerCsvImportListCreateAPIView(APIView):
    """GET/POST /api/v1/catalog/seller/imports/ — Bulk CSV product import & job log."""

    permission_classes = [IsAuthenticated, IsSeller]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(
        tags=["Catalog"],
        summary="List bulk CSV product import jobs for the authenticated seller",
        responses={200: ProductImportJobResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        jobs = CatalogContainer.list_seller_import_jobs_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(
            ProductImportJobResponseSerializer(jobs, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Catalog"],
        summary="Import seller products & SKUs from uploaded CSV file or raw csv_text",
        request=SellerCsvImportRequestSerializer,
        responses={201: ProductImportJobResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = SellerCsvImportRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded = serializer.validated_data.get("file")
        if uploaded is not None:
            filename = str(getattr(uploaded, "name", "seller-import.csv"))
            csv_text = bytes(uploaded.read()).decode("utf-8-sig", errors="replace")
        else:
            filename = str(serializer.validated_data.get("filename") or "seller-import.csv")
            csv_text = str(serializer.validated_data.get("csv_text") or "")

        result = CatalogContainer.start_seller_csv_import_use_case().execute(
            actor_user_id=UUID(str(request.user.pk)),
            filename=filename,
            csv_text=csv_text,
        )
        return Response(
            ProductImportJobResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class SellerCatalogCsvExportAPIView(APIView):
    """GET /api/v1/catalog/seller/exports/products.csv — Stream seller catalog CSV."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Catalog"],
        summary="Export authenticated seller's products & SKUs as streaming CSV",
        responses={(200, "text/csv"): OpenApiTypes.STR},
    )
    def get(self, request: Request) -> StreamingHttpResponse:
        products = CatalogContainer.list_seller_products_query().execute(
            UUID(str(request.user.pk))
        )

        def _row_stream() -> Iterator[str]:
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "name",
                    "category_slug",
                    "status",
                    "sku_code",
                    "price_thb",
                    "available_qty",
                    "attributes",
                ]
            )
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)

            for p in products:
                for sku in p.skus:
                    attrs = ";".join(f"{k}={v}" for k, v in sku.attributes.items())
                    writer.writerow(
                        [
                            p.name,
                            p.category_slug,
                            p.status.value,
                            sku.sku_code,
                            f"{sku.price_satang / 100:.2f}",
                            sku.available_qty,
                            attrs,
                        ]
                    )
                    yield buf.getvalue()
                    buf.seek(0)
                    buf.truncate(0)

        resp = StreamingHttpResponse(_row_stream(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="seller-products.csv"'
        return resp


class PublicActiveFlashSalesAPIView(APIView):
    """GET /api/v1/catalog/flash-sales/active/ — Currently running flash sale deals."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Catalog"],
        summary="List currently active time-windowed flash sale SKU deals",
        responses={200: FlashSaleItemResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        items = CatalogContainer.list_active_flash_sales_query().execute()
        return Response(
            FlashSaleItemResponseSerializer(items, many=True).data,
            status=status.HTTP_200_OK,
        )


class AdminCreateFlashSaleAPIView(APIView):
    """POST /api/v1/catalog/admin/flash-sales/ — Create a time-windowed flash sale."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Catalog"],
        summary="Create a time-windowed flash sale campaign with SKU quota caps",
        request=CreateFlashSaleCampaignRequestSerializer,
        responses={201: FlashSaleItemResponseSerializer(many=True)},
    )
    def post(self, request: Request) -> Response:
        serializer = CreateFlashSaleCampaignRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        items_tuple = tuple(
            (
                item["sku_id"],
                int(item["sale_price_satang"]),
                int(item["quota_limit"]),
                int(item.get("per_user_limit", 2)),
            )
            for item in data["items"]
        )
        created = run_audited(
            request,
            AuditAction.FLASH_SALE_CREATED,
            lambda: CatalogContainer.create_flash_sale_campaign_use_case().execute(
                name=data["name"],
                starts_at=data["starts_at"],
                ends_at=data["ends_at"],
                items=items_tuple,
            ),
            lambda items: AuditSubject(
                label=items[0].campaign_name,
                target_id=items[0].campaign_id,
                note=", ".join(item.sku_code for item in items),
            ),
        )
        return Response(
            FlashSaleItemResponseSerializer(created, many=True).data,
            status=status.HTTP_201_CREATED,
        )
