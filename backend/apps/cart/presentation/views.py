"""DRF APIViews for buyer cart management, guest preview, and guest merge."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.application.dto import (
    MergeGuestCartCommand,
    MergeGuestCartLine,
    UpsertCartItemCommand,
)
from apps.cart.container import CartContainer
from apps.cart.presentation.serializers import (
    CartViewResponseSerializer,
    GuestCartLinesRequestSerializer,
    UpsertCartItemRequestSerializer,
)


class CartDetailClearAPIView(APIView):
    """GET/DELETE /api/v1/cart/ — Inspect or empty authenticated user's cart."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        summary="Get the authenticated buyer's enriched cart",
        responses={200: CartViewResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        view = CartContainer.get_cart_query().execute(UUID(str(request.user.pk)))
        return Response(CartViewResponseSerializer(view).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Cart"],
        summary="Empty the authenticated buyer's cart",
        responses={204: None},
    )
    def delete(self, request: Request) -> Response:
        CartContainer.clear_cart_use_case().execute(UUID(str(request.user.pk)))
        return Response(status=status.HTTP_204_NO_CONTENT)


class CartItemUpsertAPIView(APIView):
    """PUT /api/v1/cart/items/ — Add or update quantity of a SKU in buyer's cart."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        summary="Set SKU quantity in cart (quantity=0 removes item)",
        request=UpsertCartItemRequestSerializer,
        responses={200: CartViewResponseSerializer},
    )
    def put(self, request: Request) -> Response:
        serializer = UpsertCartItemRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = UpsertCartItemCommand(
            user_id=UUID(str(request.user.pk)),
            sku_id=serializer.validated_data["sku_id"],
            quantity=serializer.validated_data["quantity"],
        )
        view = CartContainer.upsert_cart_item_use_case().execute(cmd)
        return Response(CartViewResponseSerializer(view).data, status=status.HTTP_200_OK)


class CartItemDeleteAPIView(APIView):
    """DELETE /api/v1/cart/items/<sku_id>/ — Remove a single SKU from cart."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        summary="Remove a SKU from the buyer's cart",
        responses={200: CartViewResponseSerializer},
    )
    def delete(self, request: Request, sku_id: UUID) -> Response:
        view = CartContainer.remove_cart_item_use_case().execute(
            user_id=UUID(str(request.user.pk)),
            sku_id=sku_id,
        )
        return Response(CartViewResponseSerializer(view).data, status=status.HTTP_200_OK)


class CartMergeGuestAPIView(APIView):
    """POST /api/v1/cart/merge/ — Merge guest local cart lines on login/register."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        summary="Merge guest cart lines into authenticated user's server cart",
        request=GuestCartLinesRequestSerializer,
        responses={200: CartViewResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = GuestCartLinesRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lines = tuple(
            MergeGuestCartLine(sku_id=item["sku_id"], quantity=item["quantity"])
            for item in serializer.validated_data["lines"]
        )
        cmd = MergeGuestCartCommand(user_id=UUID(str(request.user.pk)), lines=lines)
        view = CartContainer.merge_guest_cart_use_case().execute(cmd)
        return Response(CartViewResponseSerializer(view).data, status=status.HTTP_200_OK)


class GuestCartPreviewAPIView(APIView):
    """POST /api/v1/cart/preview/ — Enrich guest browser cart lines with live prices."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []

    @extend_schema(
        tags=["Cart"],
        summary="Preview live prices, stock, and vendor groups for guest cart lines",
        request=GuestCartLinesRequestSerializer,
        responses={200: CartViewResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = GuestCartLinesRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lines = tuple(
            (item["sku_id"], item["quantity"])
            for item in serializer.validated_data["lines"]
        )
        view = CartContainer.preview_guest_cart_query().execute(lines)
        return Response(CartViewResponseSerializer(view).data, status=status.HTTP_200_OK)
