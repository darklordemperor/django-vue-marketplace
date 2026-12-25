"""Django ORM repository for RMA DisputeTicketModel."""

from datetime import datetime
from uuid import UUID

from apps.orders.application.use_cases.disputes import DisputeTicketResult
from apps.orders.infrastructure.persistence.models import DisputeTicketModel


def _to_result(m: DisputeTicketModel) -> DisputeTicketResult:
    return DisputeTicketResult(
        id=m.id,
        sub_order_id=m.sub_order_id,
        order_id=m.order_id,
        order_number=m.order_number,
        buyer_user_id=m.buyer_user_id,
        store_id=m.store_id,
        store_name=m.store_name,
        status=m.status,
        reason=m.reason,
        evidence_url=m.evidence_url,
        seller_response=m.seller_response,
        admin_notes=m.admin_notes,
        refund_amount_satang=m.refund_amount_satang,
        resolved_at=m.resolved_at,
        created_at=m.created_at,
    )


class DjangoDisputeRepository:
    """PostgreSQL 18 repository for RMA dispute tickets with row locking."""

    def get_by_id_for_update(self, dispute_id: UUID) -> DisputeTicketResult | None:
        m = DisputeTicketModel.objects.select_for_update().filter(id=dispute_id).first()
        return _to_result(m) if m is not None else None

    def get_latest_for_sub_order(self, sub_order_id: UUID) -> DisputeTicketResult | None:
        m = (
            DisputeTicketModel.objects.filter(sub_order_id=sub_order_id)
            .order_by("-created_at", "-id")
            .first()
        )
        return _to_result(m) if m is not None else None

    def create_ticket(
        self,
        *,
        sub_order_id: UUID,
        order_id: UUID,
        order_number: str,
        buyer_user_id: UUID,
        store_id: UUID,
        store_name: str,
        reason: str,
        evidence_url: str,
    ) -> DisputeTicketResult:
        m = DisputeTicketModel.objects.create(
            sub_order_id=sub_order_id,
            order_id=order_id,
            order_number=order_number,
            buyer_user_id=buyer_user_id,
            store_id=store_id,
            store_name=store_name,
            status="open",
            reason=reason,
            evidence_url=evidence_url,
        )
        return _to_result(m)

    def save_seller_response(
        self,
        *,
        dispute_id: UUID,
        seller_response: str,
    ) -> DisputeTicketResult:
        m = DisputeTicketModel.objects.get(id=dispute_id)
        m.seller_response = seller_response
        m.status = "seller_responded"
        m.save(update_fields=["seller_response", "status", "updated_at"])
        return _to_result(m)

    def save_admin_resolution(
        self,
        *,
        dispute_id: UUID,
        status: str,
        admin_notes: str,
        refund_amount_satang: int,
        resolved_by_user_id: UUID,
        resolved_at: datetime,
    ) -> DisputeTicketResult:
        m = DisputeTicketModel.objects.get(id=dispute_id)
        m.status = status
        m.admin_notes = admin_notes
        m.refund_amount_satang = refund_amount_satang
        m.resolved_by_user_id = resolved_by_user_id
        m.resolved_at = resolved_at
        m.save(
            update_fields=[
                "status",
                "admin_notes",
                "refund_amount_satang",
                "resolved_by_user_id",
                "resolved_at",
                "updated_at",
            ]
        )
        return _to_result(m)

    def list_for_buyer(self, buyer_user_id: UUID) -> tuple[DisputeTicketResult, ...]:
        qs = DisputeTicketModel.objects.filter(buyer_user_id=buyer_user_id).order_by("-created_at")
        return tuple(_to_result(m) for m in qs[:50])

    def list_for_store(self, store_id: UUID) -> tuple[DisputeTicketResult, ...]:
        qs = DisputeTicketModel.objects.filter(store_id=store_id).order_by("-created_at")
        return tuple(_to_result(m) for m in qs[:50])

    def list_all_for_admin(self, status_filter: str = "") -> tuple[DisputeTicketResult, ...]:
        qs = DisputeTicketModel.objects.all()
        if status_filter.strip():
            qs = qs.filter(status=status_filter.strip())
        return tuple(_to_result(m) for m in qs.order_by("-created_at")[:100])
