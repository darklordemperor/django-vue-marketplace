"""Use cases for the admin history."""

from collections.abc import Callable

from apps.audit.domain.entities import AuditAction, AuditActor, AuditEntry, AuditSubject
from apps.audit.domain.repositories import AuditRepository
from shared_kernel.application.pagination import PagedResult, PageParams
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


class RunAuditedActionUseCase:
    """Runs an admin action and writes it down, in one transaction.

    Both are saved or neither is: no action without an entry, and no entry for an action that
    failed.
    """

    def __init__(self, *, uow: AbstractUnitOfWork, audit_repo: AuditRepository) -> None:
        self._uow = uow
        self._repo = audit_repo

    def execute[T](
        self,
        *,
        actor: AuditActor,
        action: AuditAction,
        run: Callable[[], T],
        describe: Callable[[T], AuditSubject],
    ) -> T:
        with self._uow:
            result = run()
            self._repo.add(actor, action, describe(result))
        return result


class ListAuditEntriesQuery:
    """Newest entries first."""

    def __init__(self, *, audit_repo: AuditRepository) -> None:
        self._repo = audit_repo

    def execute(self, page_params: PageParams) -> PagedResult[AuditEntry]:
        page = page_params.normalized()
        items, total = self._repo.list_newest(offset=page.offset, limit=page.page_size)
        return PagedResult(items=items, total_count=total, page=page.page, page_size=page.page_size)
