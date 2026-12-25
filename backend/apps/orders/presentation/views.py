"""DRF APIViews for checkout, buyer order tracking, cancellation, and seller fulfillment."""

import csv
import io
from collections.abc import Iterator
from uuid import UUID

from django.http import StreamingHttpResponse
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import (
    IsCustomer,
    IsPlatformAdmin,
    IsSeller,
    IsStaffOrAdmin,
)
from apps.audit.domain.entities import AuditAction, AuditSubject
from apps.audit.presentation.audited import run_audited
from apps.orders.application.dto import (
    AdvanceFulfillmentCommand,
    CreateCouponCommand,
    PlaceOrderCommand,
)
from apps.orders.container import OrdersContainer
from apps.orders.domain.value_objects import CouponDiscountType, FulfillmentStatus
from apps.orders.presentation.serializers import (
    AdminResolveDisputeRequestSerializer,
    AdvanceFulfillmentRequestSerializer,
    CouponPreviewRequestSerializer,
    CouponPreviewResponseSerializer,
    CouponResponseSerializer,
    CreateCouponRequestSerializer,
    DisputeTicketResponseSerializer,
    ExpiredOrdersSweepResponseSerializer,
    OpenDisputeRequestSerializer,
    OrderDetailResponseSerializer,
    PagedOrderDetailResponseSerializer,
    PagedSellerSubOrderResponseSerializer,
    PlaceOrderRequestSerializer,
    PlatformAdminAnalyticsResponseSerializer,
    SellerAnalyticsResponseSerializer,
    SellerRespondDisputeRequestSerializer,
    SellerSubOrderResponseSerializer,
)
from shared_kernel.presentation.pagination import PAGE_QUERY_PARAMETERS, parse_page_params


class CheckoutPlaceOrderAPIView(APIView):
    """POST /api/v1/orders/checkout/ — Place an atomic multi-vendor order from cart."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="Checkout buyer cart: lock/reserve stock and split into SellerSubOrders",
        request=PlaceOrderRequestSerializer,
        responses={201: OrderDetailResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = PlaceOrderRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = PlaceOrderCommand(
            buyer_user_id=UUID(str(request.user.pk)),
            **serializer.validated_data,
        )
        created = OrdersContainer.place_order_use_case().execute(cmd)
        return Response(
            OrderDetailResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class BuyerOrderListAPIView(APIView):
    """GET /api/v1/orders/ — List authenticated buyer's orders."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        operation_id="orders_buyer_list",
        tags=["Orders"],
        summary="List orders placed by the authenticated buyer, newest first (paginated)",
        parameters=PAGE_QUERY_PARAMETERS,
        responses={200: PagedOrderDetailResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        result = OrdersContainer.list_buyer_orders_query().execute(
            UUID(str(request.user.pk)),
            page_params=parse_page_params(request, default_page_size=10),
        )
        return Response(
            PagedOrderDetailResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class BuyerOrderDetailAPIView(APIView):
    """GET /api/v1/orders/<order_id>/ — Inspect a single buyer order."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        operation_id="orders_buyer_retrieve",
        tags=["Orders"],
        summary="Get detail and per-seller shipments for an owned buyer order",
        responses={200: OrderDetailResponseSerializer},
    )
    def get(self, request: Request, order_id: UUID) -> Response:
        order = OrdersContainer.get_buyer_order_detail_query().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
        )
        return Response(OrderDetailResponseSerializer(order).data, status=status.HTTP_200_OK)


class BuyerCancelOrderAPIView(APIView):
    """POST /api/v1/orders/<order_id>/cancel/ — Cancel unpaid order & release stock."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="Cancel an unpaid order and release reserved SKU stock",
        request=None,
        responses={200: OrderDetailResponseSerializer},
    )
    def post(self, request: Request, order_id: UUID) -> Response:
        cancelled = OrdersContainer.cancel_unpaid_order_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
        )
        return Response(OrderDetailResponseSerializer(cancelled).data, status=status.HTTP_200_OK)


class BuyerCancelSubOrderAPIView(APIView):
    """POST /api/v1/orders/<order_id>/sub-orders/<sub_order_id>/cancel/ — Partial cancel/refund."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="Cancel a single store sub-order (releases stock or issues partial refund)",
        request=None,
        responses={200: OrderDetailResponseSerializer},
    )
    def post(self, request: Request, order_id: UUID, sub_order_id: UUID) -> Response:
        updated = OrdersContainer.cancel_buyer_sub_order_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
            sub_order_id=sub_order_id,
        )
        return Response(OrderDetailResponseSerializer(updated).data, status=status.HTTP_200_OK)


class BuyerConfirmReceiptAPIView(APIView):
    """POST /api/v1/orders/<order_id>/sub-orders/<sub_order_id>/confirm-receipt/."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="Confirm a shipment arrived, which releases the seller's money",
        request=None,
        responses={200: OrderDetailResponseSerializer},
    )
    def post(self, request: Request, order_id: UUID, sub_order_id: UUID) -> Response:
        updated = OrdersContainer.confirm_receipt_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
            sub_order_id=sub_order_id,
        )
        return Response(OrderDetailResponseSerializer(updated).data, status=status.HTTP_200_OK)


class BuyerPreviewCouponAPIView(APIView):
    """POST /api/v1/orders/coupons/preview/ — Preview promo code discount on buyer cart."""

    permission_classes = [IsAuthenticated, IsCustomer]
    throttle_scope = "coupon_preview"

    @extend_schema(
        tags=["Orders"],
        summary="Preview a promo code discount against the authenticated buyer's cart",
        request=CouponPreviewRequestSerializer,
        responses={200: CouponPreviewResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CouponPreviewRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        preview = OrdersContainer.preview_cart_coupon_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            coupon_code=serializer.validated_data["coupon_code"],
        )
        return Response(
            CouponPreviewResponseSerializer(preview).data,
            status=status.HTTP_200_OK,
        )


class AdminCouponListCreateAPIView(APIView):
    """GET/POST /api/v1/orders/admin/coupons/ — List or create promo codes."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Orders"],
        summary="List all platform and store promo codes (Admin)",
        responses={200: CouponResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        coupons = OrdersContainer.list_coupons_query().execute()
        return Response(
            CouponResponseSerializer(coupons, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Orders"],
        summary="Create a new platform or store-scoped promo code (Admin)",
        request=CreateCouponRequestSerializer,
        responses={201: CouponResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CreateCouponRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        cmd = CreateCouponCommand(
            code=data["code"],
            discount_type=CouponDiscountType(data["discount_type"]),
            discount_value=data["discount_value"],
            store_id=data.get("store_id"),
            min_order_satang=data.get("min_order_satang", 0),
            max_uses=data.get("max_uses", 100),
            expires_at=data.get("expires_at"),
        )
        created = run_audited(
            request,
            AuditAction.COUPON_CREATED,
            lambda: OrdersContainer.create_coupon_use_case().execute(cmd),
            lambda coupon: AuditSubject(label=coupon.code, target_id=coupon.id),
        )
        return Response(CouponResponseSerializer(created).data, status=status.HTTP_201_CREATED)


class SellerSubOrderListAPIView(APIView):
    """GET /api/v1/orders/seller/sub-orders/ — List sub-orders for seller's store."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        operation_id="orders_seller_sub_orders_list",
        tags=["Orders"],
        summary="List SellerSubOrders isolated to the seller's store, newest first (paginated)",
        parameters=PAGE_QUERY_PARAMETERS,
        responses={200: PagedSellerSubOrderResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        result = OrdersContainer.page_seller_sub_orders_query().execute(
            UUID(str(request.user.pk)),
            page_params=parse_page_params(request, default_page_size=10),
        )
        return Response(
            PagedSellerSubOrderResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class SellerAdvanceFulfillmentAPIView(APIView):
    """POST /api/v1/orders/seller/sub-orders/<sub_order_id>/fulfillment/."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Advance seller shipment state (processing -> packed -> shipped -> delivered)",
        request=AdvanceFulfillmentRequestSerializer,
        responses={200: SellerSubOrderResponseSerializer},
    )
    def post(self, request: Request, sub_order_id: UUID) -> Response:
        serializer = AdvanceFulfillmentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = AdvanceFulfillmentCommand(
            actor_user_id=UUID(str(request.user.pk)),
            sub_order_id=sub_order_id,
            target_status=FulfillmentStatus(serializer.validated_data["target_status"]),
            tracking_number=serializer.validated_data.get("tracking_number", ""),
        )
        updated = OrdersContainer.advance_sub_order_fulfillment_use_case().execute(cmd)
        return Response(SellerSubOrderResponseSerializer(updated).data, status=status.HTTP_200_OK)


class SellerDashboardAnalyticsAPIView(APIView):
    """GET /api/v1/orders/seller/analytics/ — Aggregated seller revenue & stock KPIs."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Get aggregated revenue, fulfillment, and stock KPIs for seller's store",
        responses={200: SellerAnalyticsResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        metrics = OrdersContainer.get_seller_analytics_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(
            SellerAnalyticsResponseSerializer(metrics).data,
            status=status.HTTP_200_OK,
        )


class AdminPlatformAnalyticsAPIView(APIView):
    """GET /api/v1/orders/admin/analytics/ — Aggregated platform GMV & operations KPIs."""

    permission_classes = [IsAuthenticated, IsStaffOrAdmin]

    @extend_schema(
        tags=["Orders"],
        summary="Get platform-wide GMV, order, vendor, and catalog analytics",
        responses={200: PlatformAdminAnalyticsResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        metrics = OrdersContainer.get_platform_admin_analytics_query().execute()
        return Response(
            PlatformAdminAnalyticsResponseSerializer(metrics).data,
            status=status.HTTP_200_OK,
        )


class AdminExpireOverdueOrdersAPIView(APIView):
    """POST /api/v1/orders/admin/expire-overdue/ — Sweep expired reservations immediately."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Orders"],
        summary="Cancel overdue unpaid orders and release their stock reservations",
        request=None,
        responses={200: ExpiredOrdersSweepResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        # The orders are cancelled in the same transaction as this entry, so not one by one
        result = run_audited(
            request,
            AuditAction.OVERDUE_ORDERS_EXPIRED,
            lambda: OrdersContainer.expire_overdue_orders_use_case().execute(),
            lambda swept: AuditSubject(
                label=str(swept.expired_count), note=", ".join(swept.expired_order_numbers)
            ),
        )
        return Response(
            ExpiredOrdersSweepResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class SellerSubOrdersCsvExportAPIView(APIView):
    """GET /api/v1/orders/seller/exports/sub-orders.csv — Stream seller shipments CSV."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Export authenticated seller's sub-orders as streaming CSV",
        responses={(200, "text/csv"): OpenApiTypes.STR},
    )
    def get(self, request: Request) -> StreamingHttpResponse:
        subs = OrdersContainer.list_seller_sub_orders_query().execute(UUID(str(request.user.pk)))

        def _row_stream() -> Iterator[str]:
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "order_number",
                    "fulfillment_status",
                    "subtotal_thb",
                    "discount_thb",
                    "tracking_number",
                    "item_count",
                    "created_at",
                    "shipping_fee_thb",
                ]
            )
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)
            for s in subs:
                writer.writerow(
                    [
                        s.order_number,
                        s.fulfillment_status.value,
                        f"{s.subtotal_satang / 100:.2f}",
                        f"{s.discount_satang / 100:.2f}",
                        s.tracking_number,
                        len(s.items),
                        s.created_at.isoformat(),
                        f"{s.shipping_fee_satang / 100:.2f}",
                    ]
                )
                yield buf.getvalue()
                buf.seek(0)
                buf.truncate(0)

        resp = StreamingHttpResponse(_row_stream(), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="seller-sub-orders.csv"'
        return resp


class BuyerOpenDisputeAPIView(APIView):
    """POST /api/v1/orders/<order_id>/sub-orders/<sub_order_id>/dispute/."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="Report a problem with a delivered shipment, or one lost on its way",
        request=OpenDisputeRequestSerializer,
        responses={201: DisputeTicketResponseSerializer},
    )
    def post(self, request: Request, order_id: UUID, sub_order_id: UUID) -> Response:
        serializer = OpenDisputeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket = OrdersContainer.open_dispute_use_case().execute(
            buyer_user_id=UUID(str(request.user.pk)),
            order_id=order_id,
            sub_order_id=sub_order_id,
            reason=serializer.validated_data["reason"],
            evidence_url=serializer.validated_data.get("evidence_url", ""),
        )
        return Response(
            DisputeTicketResponseSerializer(ticket).data,
            status=status.HTTP_201_CREATED,
        )


class BuyerDisputeListAPIView(APIView):
    """GET /api/v1/orders/disputes/ — List buyer's own RMA dispute tickets."""

    permission_classes = [IsAuthenticated, IsCustomer]

    @extend_schema(
        tags=["Orders"],
        summary="List authenticated buyer's RMA dispute tickets",
        responses={200: DisputeTicketResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tickets = OrdersContainer.list_buyer_disputes_query().execute(UUID(str(request.user.pk)))
        return Response(
            DisputeTicketResponseSerializer(tickets, many=True).data,
            status=status.HTTP_200_OK,
        )


class SellerDisputeListAPIView(APIView):
    """GET /api/v1/orders/seller/disputes/ — List disputes for seller's store."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="List RMA dispute tickets scoped to the seller's store",
        responses={200: DisputeTicketResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        tickets = OrdersContainer.list_seller_disputes_query().execute(UUID(str(request.user.pk)))
        return Response(
            DisputeTicketResponseSerializer(tickets, many=True).data,
            status=status.HTTP_200_OK,
        )


class SellerRespondDisputeAPIView(APIView):
    """POST /api/v1/orders/seller/disputes/<dispute_id>/respond/."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Orders"],
        summary="Submit seller response to an open RMA dispute ticket",
        request=SellerRespondDisputeRequestSerializer,
        responses={200: DisputeTicketResponseSerializer},
    )
    def post(self, request: Request, dispute_id: UUID) -> Response:
        serializer = SellerRespondDisputeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = OrdersContainer.seller_respond_dispute_use_case().execute(
            actor_user_id=UUID(str(request.user.pk)),
            dispute_id=dispute_id,
            seller_response=serializer.validated_data["seller_response"],
        )
        return Response(
            DisputeTicketResponseSerializer(updated).data,
            status=status.HTTP_200_OK,
        )


class AdminDisputeListAPIView(APIView):
    """GET /api/v1/orders/admin/disputes/ — List platform-wide disputes."""

    permission_classes = [IsAuthenticated, IsStaffOrAdmin]

    @extend_schema(
        tags=["Orders"],
        summary="List platform-wide RMA dispute tickets for admin mediation",
        responses={200: DisputeTicketResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        status_filter = request.query_params.get("status", "")
        tickets = OrdersContainer.list_admin_disputes_query().execute(status_filter=status_filter)
        return Response(
            DisputeTicketResponseSerializer(tickets, many=True).data,
            status=status.HTTP_200_OK,
        )


class AdminResolveDisputeAPIView(APIView):
    """POST /api/v1/orders/admin/disputes/<dispute_id>/resolve/."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Orders"],
        summary="Resolve an RMA dispute (approve_refund with restock+clawback, or reject)",
        request=AdminResolveDisputeRequestSerializer,
        responses={200: DisputeTicketResponseSerializer},
    )
    def post(self, request: Request, dispute_id: UUID) -> Response:
        serializer = AdminResolveDisputeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        resolved = run_audited(
            request,
            AuditAction.DISPUTE_REFUNDED
            if decision == "approve_refund"
            else AuditAction.DISPUTE_REJECTED,
            lambda: OrdersContainer.admin_resolve_dispute_use_case().execute(
                admin_user_id=UUID(str(request.user.pk)),
                dispute_id=dispute_id,
                decision=decision,
                admin_notes=serializer.validated_data.get("admin_notes", ""),
            ),
            lambda ticket: AuditSubject(
                label=ticket.order_number,
                target_id=ticket.id,
                amount_satang=ticket.refund_amount_satang or None,
                note=ticket.admin_notes,
            ),
        )
        return Response(
            DisputeTicketResponseSerializer(resolved).data,
            status=status.HTTP_200_OK,
        )
