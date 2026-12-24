"""Use case: Customer submits an application to open a vendor store."""

from apps.vendors.application.dto import ApplyForVendorCommand, VendorStoreResult
from apps.vendors.domain.exceptions import VendorStoreAlreadyExistsError
from apps.vendors.domain.repositories import VendorRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError
from shared_kernel.domain.slugs import slugify_identifier


class ApplyForVendorStoreUseCase:
    """Creates a PENDING vendor store for an authenticated user."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        vendor_repo: VendorRepository,
    ) -> None:
        self._uow = uow
        self._vendor_repo = vendor_repo

    def execute(self, cmd: ApplyForVendorCommand) -> VendorStoreResult:
        """Validate store fields and persist pending store application."""
        cleaned_name = cmd.store_name.strip()
        if len(cleaned_name) < 3:
            raise ValidationDomainError("Store name must be at least 3 characters.")

        raw_slug = cmd.slug.strip() if cmd.slug and cmd.slug.strip() else cleaned_name
        slug = slugify_identifier(raw_slug, field_name="slug")
        cleaned_desc = cmd.description.strip()

        with self._uow:
            if self._vendor_repo.get_by_owner_id(cmd.owner_user_id) is not None:
                raise VendorStoreAlreadyExistsError(
                    "You have already registered or applied for a vendor store."
                )
            if self._vendor_repo.exists_by_slug(slug):
                raise VendorStoreAlreadyExistsError(
                    f"Store slug '{slug}' is already taken.",
                    details={"slug": slug},
                )
            store = self._vendor_repo.create_store(
                owner_user_id=cmd.owner_user_id,
                store_name=cleaned_name,
                slug=slug,
                description=cleaned_desc,
            )

        return VendorStoreResult.from_entity(store)
