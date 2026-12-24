"""Domain repository protocol for payout ledger entries and withdrawal requests."""

from typing import Protocol
from uuid import UUID

from apps.payouts.domain.entities import (
    LedgerEntryType,
    PayoutLedgerEntry,
    PayoutRequest,
    PayoutRequestStatus,
    SellerWalletSummary,
)


class PayoutRepository(Protocol):
    """Persistence contract for immutable payout ledger and withdrawal requests."""

    def append_ledger_entry_idempotent(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID | None,
        entry_type: LedgerEntryType,
        signed_amount_satang: int,
        description: str,
        idempotency_key: str,
    ) -> PayoutLedgerEntry: ...

    def get_seller_wallet(self, store_id: UUID) -> SellerWalletSummary: ...

    def create_payout_request(
        self,
        *,
        store_id: UUID,
        store_name: str,
        requested_by_user_id: UUID,
        amount_satang: int,
        bank_account_label: str,
    ) -> PayoutRequest: ...

    def list_requests(
        self,
        *,
        status: PayoutRequestStatus | None = None,
    ) -> tuple[PayoutRequest, ...]: ...

    def review_payout_request(
        self,
        *,
        request_id: UUID,
        approve: bool,
        admin_notes: str,
    ) -> PayoutRequest: ...
