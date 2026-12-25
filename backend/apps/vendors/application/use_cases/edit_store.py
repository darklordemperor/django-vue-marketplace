"""Use case: a seller edits their own store's details and shipping fee."""

from apps.vendors.application.dto import EditVendorStoreCommand, VendorStoreResult
from apps.vendors.domain.exceptions import VendorStoreNotFoundError
from apps.vendors.domain.repositories import VendorRepository
from apps.vendors.domain.value_objects import ShippingPolicy
from shared_kernel.application.unit_of_work import AbstractUnitOfWork


class EditVendorStoreUseCase:
    """Saves the store's details. Orders already placed keep the name and fee they had."""

    def __init__(self, *, uow: AbstractUnitOfWork, vendor_repo: VendorRepository) -> None:
        self._uow = uow
        self._vendor_repo = vendor_repo

    def execute(self, cmd: EditVendorStoreCommand) -> VendorStoreResult:
        with self._uow:
            store = self._vendor_repo.get_by_owner_for_update(cmd.owner_user_id)
            if store is None:
                raise VendorStoreNotFoundError()
            saved = self._vendor_repo.save_details(
                store.edit(
                    store_name=cmd.store_name,
                    description=cmd.description,
                    shipping=ShippingPolicy(
                        fee_satang=cmd.shipping_fee_satang,
                        free_from_satang=cmd.free_shipping_from_satang,
                    ),
                )
            )
        return VendorStoreResult.from_entity(saved)
