"""Shortcut for admin views: run an action and write it to the history."""

from collections.abc import Callable
from uuid import UUID

from rest_framework.request import Request

from apps.audit.container import AuditContainer
from apps.audit.domain.entities import AuditAction, AuditActor, AuditSubject


def run_audited[T](
    request: Request,
    action: AuditAction,
    run: Callable[[], T],
    describe: Callable[[T], AuditSubject],
) -> T:
    return AuditContainer.run_audited_action_use_case().execute(
        actor=AuditActor(
            user_id=UUID(str(request.user.pk)), email=str(getattr(request.user, "email", ""))
        ),
        action=action,
        run=run,
        describe=describe,
    )
