"""Reusable DRF role-based access control (RBAC) permission classes."""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.domain.value_objects import UserRole


class HasAnyMarketplaceRole(BasePermission):
    """Base permission verifying authenticated user possesses an allowed UserRole."""

    allowed_roles: tuple[UserRole, ...] = ()

    def has_permission(self, request: Request, view: APIView) -> bool:
        actor = request.user
        if not actor or not actor.is_authenticated or not getattr(actor, "is_active", False):
            return False
        actor_role = getattr(actor, "role", None)
        return actor_role in {role.value for role in self.allowed_roles}


class IsCustomer(HasAnyMarketplaceRole):
    """Allows customers (plus sellers/admins acting as shoppers)."""

    allowed_roles = (UserRole.CUSTOMER, UserRole.SELLER, UserRole.ADMIN)


class IsSeller(HasAnyMarketplaceRole):
    """Allows verified sellers (and platform admins when explicitly permitted)."""

    allowed_roles = (UserRole.SELLER,)


class IsStaffOrAdmin(HasAnyMarketplaceRole):
    """Allows platform support staff and administrators."""

    allowed_roles = (UserRole.STAFF, UserRole.ADMIN)


class IsPlatformAdmin(HasAnyMarketplaceRole):
    """Restricts endpoint strictly to platform administrators."""

    allowed_roles = (UserRole.ADMIN,)
