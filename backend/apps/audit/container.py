"""DI container for the admin history."""

from apps.audit.application.use_cases import ListAuditEntriesQuery, RunAuditedActionUseCase
from apps.audit.infrastructure.persistence.repositories import DjangoAuditRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class AuditContainer:
    """Factory wiring infrastructure adapters into audit use cases."""

    @staticmethod
    def run_audited_action_use_case() -> RunAuditedActionUseCase:
        return RunAuditedActionUseCase(uow=DjangoUnitOfWork(), audit_repo=DjangoAuditRepository())

    @staticmethod
    def list_audit_entries_query() -> ListAuditEntriesQuery:
        return ListAuditEntriesQuery(audit_repo=DjangoAuditRepository())
