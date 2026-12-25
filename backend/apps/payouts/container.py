"""DI container for the payouts bounded context."""

from uuid import UUID

from apps.payouts.application.use_cases import (
    CreatePayoutRequestUseCase,
    EarningsHoldUseCase,
    GetSellerWalletQuery,
    ListAdminPayoutRequestsQuery,
    RecordDeliveredSaleUseCase,
    RecordRefundClawbackUseCase,
    ReviewPayoutRequestUseCase,
)
from apps.payouts.infrastructure.persistence.repositories import DjangoPayoutRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class _PayoutVendorAdapter:
    """Resolves a seller's store via VendorsContainer lazily."""

    def require_approved_store(self, owner_user_id: UUID) -> tuple[UUID, str]:
        from apps.vendors.container import VendorsContainer

        store = VendorsContainer.require_approved_vendor_by_owner_query().execute(owner_user_id)
        return (store.id, store.store_name)

    def require_store_for_orders(self, owner_user_id: UUID) -> tuple[UUID, str]:
        from apps.vendors.container import VendorsContainer

        store = VendorsContainer.require_vendor_for_orders_query().execute(owner_user_id)
        return (store.id, store.store_name)


class PayoutsContainer:
    """Factory wiring adapters into payouts use cases & queries."""

    @staticmethod
    def record_delivered_sale_use_case() -> RecordDeliveredSaleUseCase:
        return RecordDeliveredSaleUseCase(payout_repo=DjangoPayoutRepository())

    @staticmethod
    def record_refund_clawback_use_case() -> RecordRefundClawbackUseCase:
        return RecordRefundClawbackUseCase(payout_repo=DjangoPayoutRepository())

    @staticmethod
    def earnings_hold_use_case() -> EarningsHoldUseCase:
        return EarningsHoldUseCase(payout_repo=DjangoPayoutRepository())

    @staticmethod
    def get_seller_wallet_query() -> GetSellerWalletQuery:
        return GetSellerWalletQuery(
            payout_repo=DjangoPayoutRepository(),
            vendor_port=_PayoutVendorAdapter(),
        )

    @staticmethod
    def create_payout_request_use_case() -> CreatePayoutRequestUseCase:
        return CreatePayoutRequestUseCase(
            uow=DjangoUnitOfWork(),
            payout_repo=DjangoPayoutRepository(),
            vendor_port=_PayoutVendorAdapter(),
        )

    @staticmethod
    def list_admin_payout_requests_query() -> ListAdminPayoutRequestsQuery:
        return ListAdminPayoutRequestsQuery(payout_repo=DjangoPayoutRepository())

    @staticmethod
    def review_payout_request_use_case() -> ReviewPayoutRequestUseCase:
        return ReviewPayoutRequestUseCase(
            uow=DjangoUnitOfWork(),
            payout_repo=DjangoPayoutRepository(),
        )
