"""PostgreSQL 18 Django ORM implementation of VendorRepository."""

from uuid import UUID

from django.db import IntegrityError, models

from apps.vendors.domain.entities import VendorStore
from apps.vendors.domain.exceptions import (
    VendorStoreAlreadyExistsError,
    VendorStoreNotFoundError,
)
from apps.vendors.domain.repositories import PlatformVendorCounts
from apps.vendors.domain.value_objects import VendorStatus
from apps.vendors.infrastructure.persistence.mappers import VendorMapper
from apps.vendors.infrastructure.persistence.models import VendorStoreModel
from shared_kernel.infrastructure.fresh_cache import FreshCache


class DjangoVendorRepository:
    """Concrete VendorRepository backed by PostgreSQL 18 + Redis slug cache."""

    _public_store_cache = FreshCache("vendors:public_store:v3:", ttl_seconds=300)

    def get_by_id(self, store_id: UUID) -> VendorStore | None:
        record = VendorStoreModel.objects.filter(id=store_id).first()
        return VendorMapper.to_domain(record) if record is not None else None

    def get_for_update(self, store_id: UUID) -> VendorStore | None:
        record = VendorStoreModel.objects.select_for_update().filter(id=store_id).first()
        return VendorMapper.to_domain(record) if record is not None else None

    def get_by_owner_id(self, owner_user_id: UUID) -> VendorStore | None:
        record = VendorStoreModel.objects.filter(owner_user_id=owner_user_id).first()
        return VendorMapper.to_domain(record) if record is not None else None

    def get_by_owner_for_update(self, owner_user_id: UUID) -> VendorStore | None:
        record = (
            VendorStoreModel.objects.select_for_update()
            .filter(owner_user_id=owner_user_id)
            .first()
        )
        return VendorMapper.to_domain(record) if record is not None else None

    def get_by_ids(self, store_ids: set[UUID]) -> dict[UUID, VendorStore]:
        records = VendorStoreModel.objects.filter(id__in=store_ids)
        return {rec.id: VendorMapper.to_domain(rec) for rec in records}

    def get_approved_by_slug(self, slug: str) -> VendorStore | None:
        normalized = slug.strip().lower()

        def load() -> VendorStore | None:
            record = VendorStoreModel.objects.filter(
                slug=normalized,
                status=VendorStatus.APPROVED.value,
            ).first()
            return VendorMapper.to_domain(record) if record is not None else None

        return self._public_store_cache.get_or_load(normalized, load)

    def exists_by_slug(self, slug: str) -> bool:
        return bool(VendorStoreModel.objects.filter(slug=slug).exists())

    def create_store(
        self,
        *,
        owner_user_id: UUID,
        store_name: str,
        slug: str,
        description: str,
    ) -> VendorStore:
        try:
            record = VendorStoreModel.objects.create(
                owner_user_id=owner_user_id,
                store_name=store_name,
                slug=slug,
                description=description,
                status=VendorStatus.PENDING.value,
            )
        except IntegrityError as exc:
            raise VendorStoreAlreadyExistsError(
                "Vendor store owner or slug already exists."
            ) from exc
        return VendorMapper.to_domain(record)

    def save_status(self, store: VendorStore) -> VendorStore:
        record = VendorStoreModel.objects.filter(id=store.id).first()
        if record is None:
            raise VendorStoreNotFoundError()
        record.status = store.status.value
        record.rejection_reason = store.rejection_reason
        record.save(update_fields=["status", "rejection_reason", "updated_at"])
        self._public_store_cache.forget(record.slug)
        return VendorMapper.to_domain(record)

    def save_details(self, store: VendorStore) -> VendorStore:
        record = VendorStoreModel.objects.filter(id=store.id).first()
        if record is None:
            raise VendorStoreNotFoundError()
        record.store_name = store.store_name
        record.description = store.description
        record.shipping_fee_satang = store.shipping.fee_satang
        record.free_shipping_from_satang = store.shipping.free_from_satang
        record.save(
            update_fields=[
                "store_name",
                "description",
                "shipping_fee_satang",
                "free_shipping_from_satang",
                "updated_at",
            ]
        )
        self._public_store_cache.forget(record.slug)
        return VendorMapper.to_domain(record)

    def list_stores(self, *, status: VendorStatus | None = None) -> tuple[VendorStore, ...]:
        qs = VendorStoreModel.objects.order_by("-created_at")
        if status is not None:
            qs = qs.filter(status=status.value)
        return tuple(VendorMapper.to_domain(rec) for rec in qs)

    def get_platform_vendor_counts(self) -> PlatformVendorCounts:
        agg = VendorStoreModel.objects.aggregate(
            total=models.Count("id"),
            pending=models.Count(
                "id",
                filter=models.Q(status=VendorStatus.PENDING.value),
            ),
            approved=models.Count(
                "id",
                filter=models.Q(status=VendorStatus.APPROVED.value),
            ),
            suspended=models.Count(
                "id",
                filter=models.Q(status=VendorStatus.SUSPENDED.value),
            ),
        )
        return PlatformVendorCounts(
            total_stores=int(agg["total"] or 0),
            pending_stores=int(agg["pending"] or 0),
            approved_stores=int(agg["approved"] or 0),
            suspended_stores=int(agg["suspended"] or 0),
        )
