"""DRF serializers and APIViews for Seller Wallet & Admin Payout Settlements."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.presentation.permissions import IsPlatformAdmin, IsSeller
from apps.audit.domain.entities import AuditAction, AuditSubject
from apps.audit.presentation.audited import run_audited
from apps.payouts.container import PayoutsContainer
from apps.payouts.domain.entities import LedgerEntryType, PayoutRequestStatus


class PayoutLedgerEntryResponseSerializer(serializers.Serializer):
    """Wire representation of an immutable payout ledger entry."""

    id = serializers.UUIDField(read_only=True)
    sub_order_id = serializers.UUIDField(read_only=True, allow_null=True)
    entry_type = serializers.ChoiceField(
        choices=[e.value for e in LedgerEntryType],
        read_only=True,
    )
    signed_amount_satang = serializers.IntegerField(read_only=True)
    description = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class PayoutRequestResponseSerializer(serializers.Serializer):
    """Wire representation of a seller payout withdrawal request."""

    id = serializers.UUIDField(read_only=True)
    store_id = serializers.UUIDField(read_only=True)
    store_name = serializers.CharField(read_only=True)
    amount_satang = serializers.IntegerField(read_only=True)
    bank_account_label = serializers.CharField(read_only=True)
    status = serializers.ChoiceField(
        choices=[s.value for s in PayoutRequestStatus],
        read_only=True,
    )
    admin_notes = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class SellerWalletResponseSerializer(serializers.Serializer):
    """Aggregated seller wallet balances and ledger history."""

    store_id = serializers.UUIDField(read_only=True)
    gross_earned_satang = serializers.IntegerField(read_only=True)
    platform_fees_satang = serializers.IntegerField(read_only=True)
    clawbacks_satang = serializers.IntegerField(read_only=True)
    paid_out_satang = serializers.IntegerField(read_only=True)
    pending_payout_satang = serializers.IntegerField(read_only=True)
    held_satang = serializers.IntegerField(
        read_only=True, help_text="From delivered sales whose return period has not ended."
    )
    available_balance_satang = serializers.IntegerField(read_only=True)
    entries = PayoutLedgerEntryResponseSerializer(many=True, read_only=True)
    requests = PayoutRequestResponseSerializer(many=True, read_only=True)


class CreatePayoutRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/payouts/seller/requests/."""

    amount_satang = serializers.IntegerField(min_value=100)
    bank_account_label = serializers.CharField(min_length=4, max_length=160)


class ReviewPayoutRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/payouts/admin/requests/<id>/review/."""

    action = serializers.ChoiceField(choices=["approve", "reject"])
    admin_notes = serializers.CharField(
        required=False, allow_blank=True, max_length=255, default=""
    )


class SellerWalletAPIView(APIView):
    """GET /api/v1/payouts/seller/wallet/ — Inspect seller escrow/available balance."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Payouts"],
        summary="Get seller wallet balances, 5% commission ledger, and payout requests",
        responses={200: SellerWalletResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        wallet = PayoutsContainer.get_seller_wallet_query().execute(UUID(str(request.user.pk)))
        return Response(SellerWalletResponseSerializer(wallet).data, status=status.HTTP_200_OK)


class SellerCreatePayoutRequestAPIView(APIView):
    """POST /api/v1/payouts/seller/requests/ — Request withdrawal from available balance."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Payouts"],
        summary="Create a seller payout withdrawal request under row lock",
        request=CreatePayoutRequestSerializer,
        responses={201: PayoutRequestResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CreatePayoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = PayoutsContainer.create_payout_request_use_case().execute(
            actor_user_id=UUID(str(request.user.pk)),
            amount_satang=serializer.validated_data["amount_satang"],
            bank_account_label=serializer.validated_data["bank_account_label"],
        )
        return Response(
            PayoutRequestResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class AdminPayoutRequestListAPIView(APIView):
    """GET /api/v1/payouts/admin/requests/ — List all seller payout requests."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Payouts"],
        summary="List seller payout withdrawal requests (Admin)",
        responses={200: PayoutRequestResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        reqs = PayoutsContainer.list_admin_payout_requests_query().execute()
        return Response(
            PayoutRequestResponseSerializer(reqs, many=True).data,
            status=status.HTTP_200_OK,
        )


class AdminReviewPayoutRequestAPIView(APIView):
    """POST /api/v1/payouts/admin/requests/<request_id>/review/ — Settle or reject payout."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Payouts"],
        summary="Approve (settle ledger debit) or reject a seller payout request (Admin)",
        request=ReviewPayoutRequestSerializer,
        responses={200: PayoutRequestResponseSerializer},
    )
    def post(self, request: Request, request_id: UUID) -> Response:
        serializer = ReviewPayoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        approve = serializer.validated_data["action"] == "approve"
        updated = run_audited(
            request,
            AuditAction.PAYOUT_APPROVED if approve else AuditAction.PAYOUT_REJECTED,
            lambda: PayoutsContainer.review_payout_request_use_case().execute(
                request_id=request_id,
                approve=approve,
                admin_notes=serializer.validated_data.get("admin_notes", ""),
            ),
            lambda payout: AuditSubject(
                label=payout.store_name,
                target_id=payout.id,
                amount_satang=payout.amount_satang,
                note=payout.admin_notes,
            ),
        )
        return Response(
            PayoutRequestResponseSerializer(updated).data,
            status=status.HTTP_200_OK,
        )
