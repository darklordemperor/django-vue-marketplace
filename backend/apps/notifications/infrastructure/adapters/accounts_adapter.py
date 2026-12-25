"""Reads a recipient's name and address through the accounts application layer."""

from uuid import UUID

from apps.accounts.container import AccountsContainer
from apps.notifications.application.ports import EmailRecipient
from shared_kernel.domain.exceptions import DomainError


class NotificationRecipientAdapter:
    """RecipientPort backed by accounts."""

    def get_recipient(self, user_id: UUID) -> EmailRecipient | None:
        try:
            user = AccountsContainer.get_current_user_query().execute(user_id)
        except DomainError:  # deleted or deactivated
            return None
        return EmailRecipient(email=user.email, full_name=user.full_name)
