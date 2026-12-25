"""Pure domain entities for the admin history."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class AuditAction(StrEnum):
    """Everything an admin can do that changes something for others."""

    STORE_APPROVED = "store_approved"
    STORE_SUSPENDED = "store_suspended"
    CATEGORY_CREATED = "category_created"
    FLASH_SALE_CREATED = "flash_sale_created"
    COUPON_CREATED = "coupon_created"
    PAYOUT_APPROVED = "payout_approved"
    PAYOUT_REJECTED = "payout_rejected"
    DISPUTE_REFUNDED = "dispute_refunded"
    DISPUTE_REJECTED = "dispute_rejected"
    OVERDUE_ORDERS_EXPIRED = "overdue_orders_expired"


@dataclass(frozen=True, slots=True)
class AuditActor:
    """The admin. The email is copied, so the history still makes sense if the account goes."""

    user_id: UUID
    email: str


@dataclass(frozen=True, slots=True)
class AuditSubject:
    """What the action was about. `label` is what a person recognises, such as a store name."""

    label: str
    target_id: UUID | None = None
    amount_satang: int | None = None
    note: str = ""


@dataclass(frozen=True, slots=True)
class AuditEntry:
    """One line of the history. It is never changed or deleted."""

    id: UUID
    actor: AuditActor
    action: AuditAction
    subject: AuditSubject
    request_id: str
    created_at: datetime = field(compare=False)
