"""DRF APIViews for seller stock balances, restocking, and movement ledger."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import IsSeller
from apps.inventory.application.dto import AdjustSellerStockCommand
from apps.inventory.container import InventoryContainer
from apps.inventory.presentation.serializers import (
    AdjustStockRequestSerializer,
    StockItemResponseSerializer,
    StockMovementResponseSerializer,
)


class SellerStockItemListAPIView(APIView):
    """GET /api/v1/inventory/seller/items/ — List stock balances for seller's store."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Inventory"],
        summary="List stock items owned by the authenticated seller's store",
        responses={200: StockItemResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        items = InventoryContainer.list_seller_stock_items_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(
            StockItemResponseSerializer(items, many=True).data,
            status=status.HTTP_200_OK,
        )


class SellerAdjustStockAPIView(APIView):
    """POST /api/v1/inventory/seller/skus/<sku_id>/adjust/ — Restock or adjust SKU."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Inventory"],
        summary="Adjust or restock a SKU under PostgreSQL row lock and append ledger record",
        request=AdjustStockRequestSerializer,
        responses={200: StockItemResponseSerializer},
    )
    def post(self, request: Request, sku_id: UUID) -> Response:
        serializer = AdjustStockRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = AdjustSellerStockCommand(
            actor_user_id=UUID(str(request.user.pk)),
            sku_id=sku_id,
            delta_qty=serializer.validated_data["delta_qty"],
            reason=serializer.validated_data["reason"],
        )
        updated = InventoryContainer.adjust_seller_stock_use_case().execute(cmd)
        return Response(StockItemResponseSerializer(updated).data, status=status.HTTP_200_OK)


class SellerSkuMovementHistoryAPIView(APIView):
    """GET /api/v1/inventory/seller/skus/<sku_id>/movements/ — View SKU audit ledger."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Inventory"],
        summary="List immutable stock movement history for an owned SKU",
        responses={200: StockMovementResponseSerializer(many=True)},
    )
    def get(self, request: Request, sku_id: UUID) -> Response:
        movements = InventoryContainer.list_seller_sku_movements_query().execute(
            actor_user_id=UUID(str(request.user.pk)),
            sku_id=sku_id,
        )
        return Response(
            StockMovementResponseSerializer(movements, many=True).data,
            status=status.HTTP_200_OK,
        )
