"""DRF APIViews for vendor store onboarding and admin approvals."""

from uuid import UUID

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import IsCustomer, IsPlatformAdmin, IsStaffOrAdmin
from apps.audit.domain.entities import AuditAction, AuditSubject
from apps.audit.presentation.audited import run_audited
from apps.vendors.application.dto import (
    ApplyForVendorCommand,
    EditVendorStoreCommand,
    ReviewVendorStoreCommand,
)
from apps.vendors.container import VendorsContainer
from apps.vendors.domain.value_objects import VendorReviewAction, VendorStatus
from apps.vendors.presentation.serializers import (
    ApplyForVendorRequestSerializer,
    EditVendorStoreRequestSerializer,
    PublicVendorStoreResponseSerializer,
    ReviewVendorRequestSerializer,
    VendorStoreResponseSerializer,
)
from shared_kernel.domain.exceptions import ValidationDomainError


class ApplyForVendorStoreAPIView(APIView):
    """POST /api/v1/vendors/apply/ — Apply to open a seller storefront."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Vendors"],
        summary="Submit a seller store application",
        request=ApplyForVendorRequestSerializer,
        responses={201: VendorStoreResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = ApplyForVendorRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = ApplyForVendorCommand(
            owner_user_id=UUID(str(request.user.pk)),
            store_name=serializer.validated_data["store_name"],
            slug=serializer.validated_data.get("slug") or None,
            description=serializer.validated_data.get("description", ""),
        )
        result = VendorsContainer.apply_for_vendor_use_case().execute(cmd)
        return Response(
            VendorStoreResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class MyVendorStoreAPIView(APIView):
    """GET/PUT /api/v1/vendors/me/ — See or edit your own vendor store."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Vendors"],
        summary="Get the authenticated user's vendor store",
        responses={200: VendorStoreResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        result = VendorsContainer.get_my_vendor_store_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(VendorStoreResponseSerializer(result).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Vendors"],
        summary="Edit your approved store's name, description and shipping fee",
        request=EditVendorStoreRequestSerializer,
        responses={200: VendorStoreResponseSerializer},
    )
    def put(self, request: Request) -> Response:
        serializer = EditVendorStoreRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = VendorsContainer.edit_vendor_store_use_case().execute(
            EditVendorStoreCommand(
                owner_user_id=UUID(str(request.user.pk)), **serializer.validated_data
            )
        )
        return Response(VendorStoreResponseSerializer(result).data, status=status.HTTP_200_OK)


class AdminVendorStoreListAPIView(APIView):
    """GET /api/v1/vendors/admin/stores/ — List vendor applications for moderation."""

    permission_classes = [IsAuthenticated, IsStaffOrAdmin]

    @extend_schema(
        tags=["Vendors"],
        summary="List all vendor stores (optional status filter)",
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                enum=[s.value for s in VendorStatus],
                required=False,
            )
        ],
        responses={200: VendorStoreResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        raw_status = request.query_params.get("status")
        status_filter: VendorStatus | None = None
        if raw_status:
            try:
                status_filter = VendorStatus(raw_status)
            except ValueError as exc:
                raise ValidationDomainError(f"Invalid status filter '{raw_status}'.") from exc

        results = VendorsContainer.list_vendor_stores_query().execute(status=status_filter)
        return Response(
            VendorStoreResponseSerializer(results, many=True).data,
            status=status.HTTP_200_OK,
        )


class AdminReviewVendorStoreAPIView(APIView):
    """POST /api/v1/vendors/admin/stores/<store_id>/review/ — Approve or suspend store."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Vendors"],
        summary="Approve or suspend a vendor store (promotes owner to SELLER on approve)",
        request=ReviewVendorRequestSerializer,
        responses={200: VendorStoreResponseSerializer},
    )
    def post(self, request: Request, store_id: UUID) -> Response:
        serializer = ReviewVendorRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = ReviewVendorStoreCommand(
            store_id=store_id,
            action=VendorReviewAction(serializer.validated_data["action"]),
            reason=serializer.validated_data.get("reason", ""),
        )
        approve = cmd.action == VendorReviewAction.APPROVE
        result = run_audited(
            request,
            AuditAction.STORE_APPROVED if approve else AuditAction.STORE_SUSPENDED,
            lambda: VendorsContainer.review_vendor_store_use_case().execute(cmd),
            lambda store: AuditSubject(
                label=store.store_name, target_id=store.id, note=store.rejection_reason
            ),
        )
        return Response(VendorStoreResponseSerializer(result).data, status=status.HTTP_200_OK)


class PublicVendorStoreDetailAPIView(APIView):
    """GET /api/v1/vendors/stores/<slug>/ — Public storefront profile."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Vendors"],
        summary="Get public profile and active product count for an approved vendor store",
        responses={200: PublicVendorStoreResponseSerializer},
    )
    def get(self, request: Request, slug: str) -> Response:
        result = VendorsContainer.get_public_vendor_store_query().execute(slug)
        return Response(
            PublicVendorStoreResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )
