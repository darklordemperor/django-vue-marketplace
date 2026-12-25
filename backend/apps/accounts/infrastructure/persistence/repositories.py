"""Django ORM implementation of UserRepository."""

from uuid import UUID

from django.db import IntegrityError
from django.utils import timezone

from apps.accounts.domain.entities import ShippingAddress, UserAccount
from apps.accounts.domain.exceptions import EmailAlreadyRegisteredError, UserNotFoundError
from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.mappers import UserMapper
from apps.accounts.infrastructure.persistence.models import ShippingAddressModel, UserModel


class DjangoUserRepository:
    """PostgreSQL 18 adapter implementing the domain UserRepository protocol."""

    def exists_by_email(self, email: str) -> bool:
        """Use SQL EXISTS rather than COUNT for fast uniqueness checks."""
        return bool(UserModel.objects.filter(email=email).exists())

    def get_by_id(self, user_id: UUID) -> UserAccount | None:
        """Fetch user row by UUIDv7 primary key."""
        record = UserModel.objects.filter(id=user_id).first()
        return UserMapper.to_domain(record) if record is not None else None

    def get_by_email(self, email: str) -> UserAccount | None:
        record = UserModel.objects.filter(email=email).first()
        return UserMapper.to_domain(record) if record is not None else None

    def set_password(self, *, user_id: UUID, raw_password: str) -> None:
        record = UserModel.objects.select_for_update().filter(id=user_id).first()
        if record is None:
            raise UserNotFoundError()
        record.set_password(raw_password)
        record.save(update_fields=["password", "updated_at"])

    def mark_email_verified(self, user_id: UUID) -> None:
        UserModel.objects.filter(id=user_id, email_verified_at__isnull=True).update(
            email_verified_at=timezone.now()
        )

    def get_display_names(self, user_ids: set[UUID]) -> dict[UUID, str]:
        if not user_ids:
            return {}
        rows = UserModel.objects.filter(id__in=user_ids).values_list("id", "full_name")
        return {uid: str(name) for uid, name in rows}

    def create_user(
        self,
        *,
        email: str,
        full_name: str,
        raw_password: str,
        role: UserRole,
        email_verified: bool = False,
    ) -> UserAccount:
        """Persist new user row and map to UserAccount entity."""
        try:
            record = UserModel.objects.create_user(
                email=email,
                password=raw_password,
                full_name=full_name,
                role=role.value,
                is_staff=role in {UserRole.STAFF, UserRole.ADMIN},
                email_verified_at=timezone.now() if email_verified else None,
            )
        except IntegrityError as exc:
            raise EmailAlreadyRegisteredError(email) from exc
        return UserMapper.to_domain(record)

    def authenticate(self, *, email: str, raw_password: str) -> UserAccount | None:
        """Verify email + password hash without leaking inactive account existence."""
        record = UserModel.objects.filter(email=email).first()
        if record is None:
            # Hash anyway, so response time doesn't show whether the email is registered
            UserModel().set_password(raw_password)
            return None
        if not record.check_password(raw_password):
            return None
        return UserMapper.to_domain(record)

    def update_role(self, *, user_id: UUID, role: UserRole) -> UserAccount:
        """Promote or update a user's platform role inside the current transaction."""
        record = UserModel.objects.select_for_update().filter(id=user_id).first()
        if record is None:
            raise UserNotFoundError()
        record.role = role.value
        record.is_staff = role in {UserRole.STAFF, UserRole.ADMIN}
        record.save(update_fields=["role", "is_staff", "updated_at"])
        return UserMapper.to_domain(record)


class DjangoAddressRepository:
    """PostgreSQL 18 adapter managing user shipping addresses & single-default invariant."""

    @staticmethod
    def _to_domain(rec: ShippingAddressModel) -> ShippingAddress:
        return ShippingAddress(
            id=rec.id,
            user_id=rec.user_id,
            label=rec.label,
            recipient_name=rec.recipient_name,
            phone=rec.phone,
            address_line=rec.address_line,
            district=rec.district,
            province=rec.province,
            postal_code=rec.postal_code,
            is_default=rec.is_default,
            created_at=rec.created_at,
            updated_at=rec.updated_at,
        )

    @staticmethod
    def _lock_address_book(user_id: UUID) -> None:
        """One change at a time per user, so exactly one address stays the default."""
        UserModel.objects.select_for_update(no_key=True).filter(id=user_id).first()

    def list_for_user(self, user_id: UUID) -> tuple[ShippingAddress, ...]:
        qs = ShippingAddressModel.objects.filter(user_id=user_id).order_by(
            "-is_default", "-updated_at"
        )
        return tuple(self._to_domain(r) for r in qs)

    def create_address(
        self,
        *,
        user_id: UUID,
        label: str,
        recipient_name: str,
        phone: str,
        address_line: str,
        district: str,
        province: str,
        postal_code: str,
        is_default: bool,
    ) -> ShippingAddress:
        self._lock_address_book(user_id)
        has_any = ShippingAddressModel.objects.filter(user_id=user_id).exists()
        effective_default = is_default or not has_any
        if effective_default:
            ShippingAddressModel.objects.filter(user_id=user_id, is_default=True).update(
                is_default=False
            )
        rec = ShippingAddressModel.objects.create(
            user_id=user_id,
            label=label,
            recipient_name=recipient_name,
            phone=phone,
            address_line=address_line,
            district=district,
            province=province,
            postal_code=postal_code,
            is_default=effective_default,
        )
        return self._to_domain(rec)

    def update_address(
        self,
        *,
        user_id: UUID,
        address_id: UUID,
        label: str | None = None,
        recipient_name: str | None = None,
        phone: str | None = None,
        address_line: str | None = None,
        district: str | None = None,
        province: str | None = None,
        postal_code: str | None = None,
        is_default: bool | None = None,
    ) -> ShippingAddress | None:
        self._lock_address_book(user_id)
        rec = (
            ShippingAddressModel.objects.select_for_update()
            .filter(id=address_id, user_id=user_id)
            .first()
        )
        if rec is None:
            return None
        if is_default is True and not rec.is_default:
            ShippingAddressModel.objects.filter(user_id=user_id, is_default=True).update(
                is_default=False
            )
            rec.is_default = True
        elif is_default is False:
            rec.is_default = False
        if label is not None:
            rec.label = label
        if recipient_name is not None:
            rec.recipient_name = recipient_name
        if phone is not None:
            rec.phone = phone
        if address_line is not None:
            rec.address_line = address_line
        if district is not None:
            rec.district = district
        if province is not None:
            rec.province = province
        if postal_code is not None:
            rec.postal_code = postal_code
        rec.save()
        return self._to_domain(rec)

    def delete_address(self, *, user_id: UUID, address_id: UUID) -> bool:
        self._lock_address_book(user_id)
        rec = ShippingAddressModel.objects.filter(id=address_id, user_id=user_id).first()
        if rec is None:
            return False
        was_default = bool(rec.is_default)
        rec.delete()
        if was_default:
            replacement = (
                ShippingAddressModel.objects.filter(user_id=user_id)
                .order_by("-updated_at")
                .first()
            )
            if replacement is not None:
                replacement.is_default = True
                replacement.save(update_fields=["is_default", "updated_at"])
        return True
