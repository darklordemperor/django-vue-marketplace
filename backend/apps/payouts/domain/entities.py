"""Pure domain entities and commission math for marketplace payouts."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

PLATFORM_COMMISSION_BPS = 500  # 5.00% platform fee in basis points


class LedgerEntryType(StrEnum):
    """Immutable double-entry ledger movement types."""

    GROSS_SALE = "gross_sale"
    PLATFORM_FEE = "platform_fee"
    REFUND_CLAWBACK = "refund_clawback"
    PAYOUT_SETTLEMENT = "payout_settlement"


class PayoutRequestStatus(StrEnum):
    """Seller payout withdrawal request lifecycle."""

    PENDING = "pending"
    PAID = "paid"
    REJECTED = "rejected"


def compute_platform_fee_satang(net_sale_satang: int) -> int:
    """Calculate 5% platform commission in exact integer satang."""
    if net_sale_satang <= 0:
        return 0
    return (net_sale_satang * PLATFORM_COMMISSION_BPS) // 10_000


@dataclass(frozen=True, slots=True)
class PayoutLedgerEntry:
    """Single immutable satang credit/debit row in a vendor's payout ledger."""

    id: UUID
    store_id: UUID
    sub_order_id: UUID | None
    entry_type: LedgerEntryType
    signed_amount_satang: int
    description: str
    idempotency_key: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class PayoutRequest:
    """Seller withdrawal request reviewed and settled by Platform Admin."""

    id: UUID
    store_id: UUID
    store_name: str
    requested_by_user_id: UUID
    amount_satang: int
    bank_account_label: str
    status: PayoutRequestStatus
    admin_notes: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class SellerWalletSummary:
    """Aggregated seller wallet balances computed from immutable ledger entries."""

    store_id: UUID
    gross_earned_satang: int
    platform_fees_satang: int
    clawbacks_satang: int
    paid_out_satang: int
    pending_payout_satang: int
    held_satang: int
    available_balance_satang: int
    entries: tuple[PayoutLedgerEntry, ...]
    requests: tuple[PayoutRequest, ...]
