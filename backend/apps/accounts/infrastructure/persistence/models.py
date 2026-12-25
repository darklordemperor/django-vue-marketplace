"""PostgreSQL 18 Django ORM model for user accounts."""

from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from apps.accounts.domain.value_objects import UserRole
from shared_kernel.infrastructure.models import UUIDv7TimestampedModel


class UserManager(BaseUserManager["UserModel"]):
    """Custom manager using normalized lowercase email as unique identifier."""

    def create_user(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> UserModel:
        if not email:
            raise ValueError("Email address is required.")
        normalized_email = self.normalize_email(email).strip().lower()
        extra_fields.setdefault("role", UserRole.CUSTOMER.value)
        user: UserModel = self.model(email=normalized_email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        **extra_fields: Any,
    ) -> UserModel:
        extra_fields["role"] = UserRole.ADMIN.value
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        extra_fields.setdefault("full_name", "Platform Administrator")
        return self.create_user(email=email, password=password, **extra_fields)


class UserModel(AbstractBaseUser, PermissionsMixin, UUIDv7TimestampedModel):
    """PostgreSQL 18 users table with UUIDv7 primary key and role constraint."""

    ROLE_CHOICES = [
        (UserRole.CUSTOMER.value, "Customer"),
        (UserRole.SELLER.value, "Seller"),
        (UserRole.STAFF.value, "Staff"),
        (UserRole.ADMIN.value, "Admin"),
    ]

    email = models.EmailField(unique=True, max_length=255)
    full_name = models.CharField(max_length=150)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=UserRole.CUSTOMER.value,
    )
    email_verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["role", "created_at"], name="idx_users_role_created_at"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    role__in=[
                        UserRole.CUSTOMER.value,
                        UserRole.SELLER.value,
                        UserRole.STAFF.value,
                        UserRole.ADMIN.value,
                    ]
                ),
                name="users_role_valid_check",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"


class ShippingAddressModel(UUIDv7TimestampedModel):
    """PostgreSQL 18 shipping_addresses table with partial unique default constraint."""

    user = models.ForeignKey(
        UserModel,
        on_delete=models.CASCADE,
        related_name="shipping_addresses",
    )
    label = models.CharField(max_length=60, default="Home")
    recipient_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=32)
    address_line = models.CharField(max_length=300)
    district = models.CharField(max_length=100, blank=True, default="")
    province = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "shipping_addresses"
        ordering = ("-is_default", "-updated_at")
        indexes = [
            models.Index(
                fields=["user", "is_default"],
                name="idx_ship_addr_user_default",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(is_default=True),
                name="uq_one_default_address_per_user",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.label} - {self.recipient_name}"
