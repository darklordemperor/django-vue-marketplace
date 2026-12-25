"""Django ORM implementation of AuditRepository."""

from apps.audit.domain.entities import AuditAction, AuditActor, AuditEntry, AuditSubject
from apps.audit.infrastructure.persistence.models import AuditEntryModel
from shared_kernel.infrastructure.observability import request_id_var


class DjangoAuditRepository:
    """Append-only storage in PostgreSQL."""

    def add(self, actor: AuditActor, action: AuditAction, subject: AuditSubject) -> None:
        AuditEntryModel.objects.create(
            actor_user_id=actor.user_id,
            actor_email=actor.email,
            action=action.value,
            target_id=subject.target_id,
            target_label=subject.label[:200],
            amount_satang=subject.amount_satang,
            note=subject.note,
            # Finds everything else this request did in the logs
            request_id=request_id_var.get()[:64],
        )

    def list_newest(self, *, offset: int, limit: int) -> tuple[tuple[AuditEntry, ...], int]:
        rows = AuditEntryModel.objects.all()
        entries = tuple(self._to_domain(row) for row in rows[offset : offset + limit])
        return entries, rows.count()

    @staticmethod
    def _to_domain(row: AuditEntryModel) -> AuditEntry:
        return AuditEntry(
            id=row.id,
            actor=AuditActor(user_id=row.actor_user_id, email=row.actor_email),
            action=AuditAction(row.action),
            subject=AuditSubject(
                label=row.target_label,
                target_id=row.target_id,
                amount_satang=row.amount_satang,
                note=row.note,
            ),
            request_id=row.request_id,
            created_at=row.created_at,
        )
