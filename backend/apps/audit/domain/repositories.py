"""Repository contract for the admin history. There is no way to change or delete an entry."""

from typing import Protocol

from apps.audit.domain.entities import AuditAction, AuditActor, AuditEntry, AuditSubject


class AuditRepository(Protocol):
    """Append-only storage."""

    def add(self, actor: AuditActor, action: AuditAction, subject: AuditSubject) -> None: ...

    def list_newest(self, *, offset: int, limit: int) -> tuple[tuple[AuditEntry, ...], int]: ...
