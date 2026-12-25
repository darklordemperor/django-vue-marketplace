"""Application use cases for marketplace commission, escrow release, and payouts."""

from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from apps.payouts.domain.entities import (
    LedgerEntryType,
    PayoutRequest,
    PayoutRequestStatus,
    SellerWalletSummary,
    compute_platform_fee_satang,
)
from apps.payouts.domain.repositories import PayoutRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class PayoutVendorPort(Protocol):
    """Outbound port resolving a seller to their (store_id, store_name)."""

    def require_approved_store(self, owner_user_id: UUID) -> tuple[UUID, str]: ...

    def require_store_for_orders(self, owner_user_id: UUID) -> tuple[UUID, str]:
        """Also answers for a suspended store, which may look but not withdraw."""
        ...


class RecordDeliveredSaleUseCase:
    """Credits a delivered sale, held until release_at, and debits 5% of the goods."""

    def __init__(self, *, payout_repo: PayoutRepository) -> None:
        self._repo = payout_repo

    def execute(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        order_number: str,
        goods_satang: int,
        shipping_fee_satang: int,
        release_at: datetime,
    ) -> None:
        if goods_satang <= 0:
            return
        # The shipping fee goes to the seller in full: they pay the carrier with it
        fee_satang = compute_platform_fee_satang(goods_satang)
        self._repo.hold_earnings(
            store_id=store_id, sub_order_id=sub_order_id, release_at=release_at
        )
        self._repo.append_ledger_entry_idempotent(
            store_id=store_id,
            sub_order_id=sub_order_id,
            entry_type=LedgerEntryType.GROSS_SALE,
            signed_amount_satang=goods_satang + shipping_fee_satang,
            description=f"Escrow release for delivered {order_number}",
            idempotency_key=f"gross-sale:{sub_order_id}",
        )
        if fee_satang > 0:
            self._repo.append_ledger_entry_idempotent(
                store_id=store_id,
                sub_order_id=sub_order_id,
                entry_type=LedgerEntryType.PLATFORM_FEE,
                signed_amount_satang=-fee_satang,
                description=f"5% platform commission on {order_number}",
                idempotency_key=f"platform-fee:{sub_order_id}",
            )


class RecordRefundClawbackUseCase:
    """Records a ledger clawback when a delivered sub-order is refunded via RMA dispute."""

    def __init__(self, *, payout_repo: PayoutRepository) -> None:
        self._repo = payout_repo

    def execute(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID,
        order_number: str,
        goods_satang: int,
        shipping_fee_satang: int,
    ) -> None:
        if goods_satang <= 0:
            return
        fee_satang = compute_platform_fee_satang(goods_satang)
        clawback_satang = goods_satang + shipping_fee_satang - fee_satang
        self._repo.append_ledger_entry_idempotent(
            store_id=store_id,
            sub_order_id=sub_order_id,
            entry_type=LedgerEntryType.REFUND_CLAWBACK,
            signed_amount_satang=-clawback_satang,
            description=f"Dispute refund clawback for {order_number}",
            idempotency_key=f"refund-clawback:{sub_order_id}",
        )


class EarningsHoldUseCase:
    """Decides, for one delivered sale, whether the seller may withdraw its money yet."""

    def __init__(self, *, payout_repo: PayoutRepository) -> None:
        self._repo = payout_repo

    def hold_for_dispute(self, *, store_id: UUID, sub_order_id: UUID) -> None:
        self._repo.mark_disputed(store_id=store_id, sub_order_id=sub_order_id)

    def release(self, *, sub_order_id: UUID) -> None:
        self._repo.release_earnings(sub_order_id=sub_order_id, now=datetime.now(UTC))


class GetSellerWalletQuery:
    """Returns aggregated available balance, fees, ledger entries, and payout requests."""

    def __init__(
        self,
        *,
        payout_repo: PayoutRepository,
        vendor_port: PayoutVendorPort,
    ) -> None:
        self._repo = payout_repo
        self._vendor_port = vendor_port

    def execute(self, actor_user_id: UUID) -> SellerWalletSummary:
        store_id, _ = self._vendor_port.require_store_for_orders(actor_user_id)
        return self._repo.get_seller_wallet(store_id)


class CreatePayoutRequestUseCase:
    """Allows an approved seller to request a payout from available balance."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        payout_repo: PayoutRepository,
        vendor_port: PayoutVendorPort,
    ) -> None:
        self._uow = uow
        self._repo = payout_repo
        self._vendor_port = vendor_port

    def execute(
        self,
        *,
        actor_user_id: UUID,
        amount_satang: int,
        bank_account_label: str,
    ) -> PayoutRequest:
        if len(bank_account_label.strip()) < 4:
            raise ValidationDomainError("Bank account label must be at least 4 characters.")
        store_id, store_name = self._vendor_port.require_approved_store(actor_user_id)
        with self._uow:
            return self._repo.create_payout_request(
                store_id=store_id,
                store_name=store_name,
                requested_by_user_id=actor_user_id,
                amount_satang=amount_satang,
                bank_account_label=bank_account_label,
            )


class ListAdminPayoutRequestsQuery:
    """Admin query listing seller payout requests."""

    def __init__(self, *, payout_repo: PayoutRepository) -> None:
        self._repo = payout_repo

    def execute(
        self,
        *,
        status: PayoutRequestStatus | None = None,
    ) -> tuple[PayoutRequest, ...]:
        return self._repo.list_requests(status=status)


class ReviewPayoutRequestUseCase:
    """Admin approves (settles ledger debit) or rejects a pending seller payout request."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        payout_repo: PayoutRepository,
    ) -> None:
        self._uow = uow
        self._repo = payout_repo

    def execute(
        self,
        *,
        request_id: UUID,
        approve: bool,
        admin_notes: str = "",
    ) -> PayoutRequest:
        with self._uow:
            return self._repo.review_payout_request(
                request_id=request_id,
                approve=approve,
                admin_notes=admin_notes,
            )
