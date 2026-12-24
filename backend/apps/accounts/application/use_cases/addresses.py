"""Use cases for saved buyer shipping addresses and cross-module user display names."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.accounts.domain.entities import ShippingAddress
from apps.accounts.domain.repositories import AddressRepository, UserRepository
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import NotFoundDomainError


@dataclass(frozen=True, slots=True)
class ShippingAddressResult:
    """Wire-ready saved shipping address DTO."""

    id: UUID
    label: str
    recipient_name: str
    phone: str
    address_line: str
    district: str
    province: str
    postal_code: str
    is_default: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: ShippingAddress) -> ShippingAddressResult:
        return cls(
            id=entity.id,
            label=entity.label,
            recipient_name=entity.recipient_name,
            phone=entity.phone,
            address_line=entity.address_line,
            district=entity.district,
            province=entity.province,
            postal_code=entity.postal_code,
            is_default=entity.is_default,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class CreateAddressCommand:
    """Command to add a shipping address to a user's address book."""

    user_id: UUID
    label: str
    recipient_name: str
    phone: str
    address_line: str
    district: str
    province: str
    postal_code: str
    is_default: bool = False


@dataclass(frozen=True, slots=True)
class UpdateAddressCommand:
    """Command to update an existing saved shipping address."""

    user_id: UUID
    address_id: UUID
    label: str | None = None
    recipient_name: str | None = None
    phone: str | None = None
    address_line: str | None = None
    district: str | None = None
    province: str | None = None
    postal_code: str | None = None
    is_default: bool | None = None


class ListUserAddressesQuery:
    """Returns all saved addresses belonging to the authenticated user."""

    def __init__(self, *, address_repo: AddressRepository) -> None:
        self._address_repo = address_repo

    def execute(self, user_id: UUID) -> tuple[ShippingAddressResult, ...]:
        rows = self._address_repo.list_for_user(user_id)
        return tuple(ShippingAddressResult.from_entity(r) for r in rows)


class CreateUserAddressUseCase:
    """Creates a saved shipping address while preserving the single-default constraint."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        address_repo: AddressRepository,
    ) -> None:
        self._uow = uow
        self._address_repo = address_repo

    def execute(self, cmd: CreateAddressCommand) -> ShippingAddressResult:
        with self._uow:
            created = self._address_repo.create_address(
                user_id=cmd.user_id,
                label=cmd.label.strip() or "Home",
                recipient_name=cmd.recipient_name.strip(),
                phone=cmd.phone.strip(),
                address_line=cmd.address_line.strip(),
                district=cmd.district.strip(),
                province=cmd.province.strip(),
                postal_code=cmd.postal_code.strip(),
                is_default=cmd.is_default,
            )
        return ShippingAddressResult.from_entity(created)


class UpdateUserAddressUseCase:
    """Updates an owned saved shipping address (including switching default)."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        address_repo: AddressRepository,
    ) -> None:
        self._uow = uow
        self._address_repo = address_repo

    def execute(self, cmd: UpdateAddressCommand) -> ShippingAddressResult:
        with self._uow:
            updated = self._address_repo.update_address(
                user_id=cmd.user_id,
                address_id=cmd.address_id,
                label=cmd.label.strip() if cmd.label is not None else None,
                recipient_name=(
                    cmd.recipient_name.strip() if cmd.recipient_name is not None else None
                ),
                phone=cmd.phone.strip() if cmd.phone is not None else None,
                address_line=cmd.address_line.strip() if cmd.address_line is not None else None,
                district=cmd.district.strip() if cmd.district is not None else None,
                province=cmd.province.strip() if cmd.province is not None else None,
                postal_code=cmd.postal_code.strip() if cmd.postal_code is not None else None,
                is_default=cmd.is_default,
            )
        if updated is None:
            raise NotFoundDomainError("Shipping address was not found.")
        return ShippingAddressResult.from_entity(updated)


class DeleteUserAddressUseCase:
    """Deletes an owned shipping address."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        address_repo: AddressRepository,
    ) -> None:
        self._uow = uow
        self._address_repo = address_repo

    def execute(self, *, user_id: UUID, address_id: UUID) -> None:
        with self._uow:
            deleted = self._address_repo.delete_address(user_id=user_id, address_id=address_id)
        if not deleted:
            raise NotFoundDomainError("Shipping address was not found.")


class GetUserDisplayNamesQuery:
    """Cross-module batched lookup returning {user_id: full_name}."""

    def __init__(self, *, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def execute(self, user_ids: set[UUID]) -> dict[UUID, str]:
        return self._user_repo.get_display_names(user_ids)
