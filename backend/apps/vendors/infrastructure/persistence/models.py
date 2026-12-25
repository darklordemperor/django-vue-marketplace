"""PostgreSQL 18 ORM model for vendor_stores."""

from django.db import models

from apps.vendors.domain.value_objects import VendorStatus
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class VendorStoreModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 vendor_stores table with UUIDv7 PK and status CheckConstraint."""

    STATUS_CHOICES = [
        (VendorStatus.PENDING.value, "Pending"),
        (VendorStatus.APPROVED.value, "Approved"),
        (VendorStatus.SUSPENDED.value, "Suspended"),
    ]

    owner_user_id = models.UUIDField(unique=True)
    store_name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=VendorStatus.PENDING.value,
    )
    rejection_reason = models.CharField(max_length=255, blank=True, default="")

    shipping_fee_satang = models.PositiveIntegerField(default=0, db_default=0)
    free_shipping_from_satang = models.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        db_table = "vendor_stores"
        indexes = [
            models.Index(
                fields=["status", "created_at"],
                name="idx_vendors_status_created_at",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[
                        VendorStatus.PENDING.value,
                        VendorStatus.APPROVED.value,
                        VendorStatus.SUSPENDED.value,
                    ]
                ),
                name="vendor_stores_status_valid_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.store_name} ({self.status})"
