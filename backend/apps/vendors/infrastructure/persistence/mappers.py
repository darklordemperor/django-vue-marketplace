"""ORM <-> Domain Entity mapper for VendorStore."""

from apps.vendors.domain.entities import VendorStore
from apps.vendors.domain.value_objects import ShippingPolicy, VendorStatus
from apps.vendors.infrastructure.persistence.models import VendorStoreModel


class VendorMapper:
    """Translates VendorStoreModel rows into VendorStore entities."""

    @staticmethod
    def to_domain(record: VendorStoreModel) -> VendorStore:
        return VendorStore(
            id=record.id,
            owner_user_id=record.owner_user_id,
            store_name=record.store_name,
            slug=record.slug,
            description=record.description,
            status=VendorStatus(record.status),
            rejection_reason=record.rejection_reason,
            created_at=record.created_at,
            updated_at=record.updated_at,
            shipping=ShippingPolicy(
                fee_satang=record.shipping_fee_satang,
                free_from_satang=record.free_shipping_from_satang,
            ),
        )
