"""Adapter bridging vendors AccountRolePromotionPort to accounts application layer."""

from uuid import UUID

from apps.accounts.container import AccountsContainer


class AccountRolePromotionAdapter:
    """Calls accounts PromoteUserToSellerUseCase without touching accounts ORM models."""

    def promote_to_seller(self, user_id: UUID) -> None:
        AccountsContainer.promote_to_seller_use_case().execute(user_id)
