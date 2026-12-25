"""PostgreSQL 18 Django ORM implementation of PayoutRepository."""

from datetime import UTC, datetime
from uuid import UUID

from django.db import connection, models

from apps.payouts.domain.entities import (
    LedgerEntryType,
    PayoutLedgerEntry,
    PayoutRequest,
    PayoutRequestStatus,
    SellerWalletSummary,
)
from apps.payouts.infrastructure.persistence.models import (
    EarningsHoldModel,
    PayoutLedgerEntryModel,
    PayoutRequestModel,
)
from shared_kernel.domain.exceptions import (
    ConflictDomainError,
    NotFoundDomainError,
    ValidationDomainError,
)


class DjangoPayoutRepository:
    """Concrete PayoutRepository with idempotent ledger writes and per-store locks."""

    @staticmethod
    def _entry_to_domain(rec: PayoutLedgerEntryModel) -> PayoutLedgerEntry:
        return PayoutLedgerEntry(
            id=rec.id,
            store_id=rec.store_id,
            sub_order_id=rec.sub_order_id,
            entry_type=LedgerEntryType(rec.entry_type),
            signed_amount_satang=int(rec.signed_amount_satang),
            description=rec.description,
            idempotency_key=rec.idempotency_key,
            created_at=rec.created_at,
        )

    @staticmethod
    def _req_to_domain(rec: PayoutRequestModel) -> PayoutRequest:
        return PayoutRequest(
            id=rec.id,
            store_id=rec.store_id,
            store_name=rec.store_name,
            requested_by_user_id=rec.requested_by_user_id,
            amount_satang=int(rec.amount_satang),
            bank_account_label=rec.bank_account_label,
            status=PayoutRequestStatus(rec.status),
            admin_notes=rec.admin_notes,
            created_at=rec.created_at,
            updated_at=rec.updated_at,
        )

    @staticmethod
    def _lock_wallet(store_id: UUID) -> None:
        """One withdrawal or approval at a time per store, until the transaction ends.

        An approval moves money from the requests table to the ledger. Without this lock a
        balance read halfway through would find the withdrawal in neither.
        """
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                [f"payout-wallet:{store_id}"],
            )

    def append_ledger_entry_idempotent(
        self,
        *,
        store_id: UUID,
        sub_order_id: UUID | None,
        entry_type: LedgerEntryType,
        signed_amount_satang: int,
        description: str,
        idempotency_key: str,
    ) -> PayoutLedgerEntry:
        rec, _ = PayoutLedgerEntryModel.objects.get_or_create(
            idempotency_key=idempotency_key,
            defaults={
                "store_id": store_id,
                "sub_order_id": sub_order_id,
                "entry_type": entry_type.value,
                "signed_amount_satang": signed_amount_satang,
                "description": description[:255],
            },
        )
        return self._entry_to_domain(rec)

    def hold_earnings(
        self, *, store_id: UUID, sub_order_id: UUID, release_at: datetime
    ) -> None:
        EarningsHoldModel.objects.get_or_create(
            sub_order_id=sub_order_id,
            defaults={"store_id": store_id, "release_at": release_at},
        )

    def mark_disputed(self, *, store_id: UUID, sub_order_id: UUID) -> None:
        # A sale from before holds existed has none yet
        EarningsHoldModel.objects.update_or_create(
            sub_order_id=sub_order_id,
            defaults={"is_disputed": True},
            create_defaults={
                "store_id": store_id,
                "release_at": datetime.now(UTC),
                "is_disputed": True,
            },
        )

    def release_earnings(self, *, sub_order_id: UUID, now: datetime) -> None:
        EarningsHoldModel.objects.filter(sub_order_id=sub_order_id).update(
            is_disputed=False, release_at=now
        )

    @staticmethod
    def _compute_held(store_id: UUID) -> int:
        """Money of delivered sales the seller must still wait for."""
        held_sales = EarningsHoldModel.objects.filter(store_id=store_id).filter(
            models.Q(is_disputed=True) | models.Q(release_at__gt=datetime.now(UTC))
        )
        agg = PayoutLedgerEntryModel.objects.filter(
            store_id=store_id, sub_order_id__in=held_sales.values("sub_order_id")
        ).aggregate(net=models.Sum("signed_amount_satang"))
        return max(0, int(agg["net"] or 0))

    def _compute_balances(self, store_id: UUID) -> tuple[int, int, int, int, int, int, int]:
        agg = PayoutLedgerEntryModel.objects.filter(store_id=store_id).aggregate(
            gross=models.Sum(
                "signed_amount_satang",
                filter=models.Q(entry_type=LedgerEntryType.GROSS_SALE.value),
            ),
            fees=models.Sum(
                "signed_amount_satang",
                filter=models.Q(entry_type=LedgerEntryType.PLATFORM_FEE.value),
            ),
            clawbacks=models.Sum(
                "signed_amount_satang",
                filter=models.Q(entry_type=LedgerEntryType.REFUND_CLAWBACK.value),
            ),
            paid_out=models.Sum(
                "signed_amount_satang",
                filter=models.Q(entry_type=LedgerEntryType.PAYOUT_SETTLEMENT.value),
            ),
            net=models.Sum("signed_amount_satang"),
        )
        pending_agg = PayoutRequestModel.objects.filter(
            store_id=store_id,
            status=PayoutRequestStatus.PENDING.value,
        ).aggregate(total=models.Sum("amount_satang"))

        gross = int(agg["gross"] or 0)
        fees = abs(int(agg["fees"] or 0))
        clawbacks = abs(int(agg["clawbacks"] or 0))
        paid_out = abs(int(agg["paid_out"] or 0))
        pending_amt = int(pending_agg["total"] or 0)
        net_ledger = int(agg["net"] or 0)
        held = self._compute_held(store_id)
        available = max(0, net_ledger - held - pending_amt)
        return (gross, fees, clawbacks, paid_out, pending_amt, held, available)

    @staticmethod
    def _compute_net_ledger(store_id: UUID) -> int:
        agg = PayoutLedgerEntryModel.objects.filter(store_id=store_id).aggregate(
            net=models.Sum("signed_amount_satang")
        )
        return int(agg["net"] or 0)

    def get_seller_wallet(self, store_id: UUID) -> SellerWalletSummary:
        gross, fees, clawbacks, paid_out, pending_amt, held, available = self._compute_balances(
            store_id
        )
        entries = tuple(
            self._entry_to_domain(r)
            for r in PayoutLedgerEntryModel.objects.filter(store_id=store_id)[:30]
        )
        reqs = tuple(
            self._req_to_domain(r)
            for r in PayoutRequestModel.objects.filter(store_id=store_id)[:20]
        )
        return SellerWalletSummary(
            store_id=store_id,
            gross_earned_satang=gross,
            platform_fees_satang=fees,
            clawbacks_satang=clawbacks,
            paid_out_satang=paid_out,
            pending_payout_satang=pending_amt,
            held_satang=held,
            available_balance_satang=available,
            entries=entries,
            requests=reqs,
        )

    def create_payout_request(
        self,
        *,
        store_id: UUID,
        store_name: str,
        requested_by_user_id: UUID,
        amount_satang: int,
        bank_account_label: str,
    ) -> PayoutRequest:
        self._lock_wallet(store_id)
        *_, available = self._compute_balances(store_id)
        if amount_satang <= 0:
            raise ValidationDomainError("Payout amount must be positive.")
        if amount_satang > available:
            raise ConflictDomainError(
                f"Requested payout ({amount_satang} satang) exceeds available balance "
                f"({available} satang)."
            )
        rec = PayoutRequestModel.objects.create(
            store_id=store_id,
            store_name=store_name,
            requested_by_user_id=requested_by_user_id,
            amount_satang=amount_satang,
            bank_account_label=bank_account_label.strip(),
            status=PayoutRequestStatus.PENDING.value,
        )
        return self._req_to_domain(rec)

    def list_requests(
        self,
        *,
        status: PayoutRequestStatus | None = None,
    ) -> tuple[PayoutRequest, ...]:
        qs = PayoutRequestModel.objects.order_by("-created_at")
        if status is not None:
            qs = qs.filter(status=status.value)
        return tuple(self._req_to_domain(r) for r in qs[:50])

    def review_payout_request(
        self,
        *,
        request_id: UUID,
        approve: bool,
        admin_notes: str,
    ) -> PayoutRequest:
        rec = PayoutRequestModel.objects.select_for_update().filter(id=request_id).first()
        if rec is None:
            raise NotFoundDomainError("Payout request was not found.")
        if rec.status != PayoutRequestStatus.PENDING.value:
            raise ConflictDomainError(f"Payout request is already '{rec.status}'.")

        self._lock_wallet(rec.store_id)
        if approve:
            # The balance can have dropped since the request, when a sale was refunded
            earned = self._compute_net_ledger(rec.store_id) - self._compute_held(rec.store_id)
            if rec.amount_satang > earned:
                raise ConflictDomainError(
                    f"The seller now has {max(0, earned)} satang, less than the "
                    f"{rec.amount_satang} satang requested. Reject this request."
                )
            self.append_ledger_entry_idempotent(
                store_id=rec.store_id,
                sub_order_id=None,
                entry_type=LedgerEntryType.PAYOUT_SETTLEMENT,
                signed_amount_satang=-int(rec.amount_satang),
                description=f"Payout settled to {rec.bank_account_label}",
                idempotency_key=f"payout-settlement:{rec.id}",
            )
            rec.status = PayoutRequestStatus.PAID.value
        else:
            rec.status = PayoutRequestStatus.REJECTED.value

        rec.admin_notes = admin_notes.strip()[:255]
        rec.save(update_fields=["status", "admin_notes", "updated_at"])
        return self._req_to_domain(rec)
