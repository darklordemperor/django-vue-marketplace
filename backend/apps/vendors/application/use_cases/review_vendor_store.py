"""Use case: Platform Admin approves or suspends a vendor store."""

from apps.vendors.application.dto import ReviewVendorStoreCommand, VendorStoreResult
from apps.vendors.application.ports import AccountRolePromotionPort
from apps.vendors.domain.exceptions import VendorStoreNotFoundError
from apps.vendors.domain.repositories import VendorRepository
from apps.vendors.domain.value_objects import VendorReviewAction
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


class ReviewVendorStoreUseCase:
    """Moderates a vendor store and promotes approved owners to SELLER atomically."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        vendor_repo: VendorRepository,
        account_role_port: AccountRolePromotionPort,
    ) -> None:
        self._uow = uow
        self._vendor_repo = vendor_repo
        self._account_role_port = account_role_port

    def execute(self, cmd: ReviewVendorStoreCommand) -> VendorStoreResult:
        """Apply state transition under row lock and synchronize owner role."""
        with self._uow:
            store = self._vendor_repo.get_for_update(cmd.store_id)
            if store is None:
                raise VendorStoreNotFoundError()

            if cmd.action == VendorReviewAction.APPROVE:
                updated = self._vendor_repo.save_status(store.approve())
                self._account_role_port.promote_to_seller(updated.owner_user_id)
            else:
                updated = self._vendor_repo.save_status(store.suspend(cmd.reason))

        return VendorStoreResult.from_entity(updated)
