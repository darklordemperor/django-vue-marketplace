"""HTTP Request/Response serializers (transport DTOs) for accounts."""

from rest_framework import serializers

from apps.accounts.domain.value_objects import UserRole


class RegisterRequestSerializer(serializers.Serializer):
    """Transport validation for POST /api/v1/auth/register/."""

    email = serializers.EmailField(max_length=255)
    full_name = serializers.CharField(min_length=2, max_length=150)
    password = serializers.CharField(min_length=8, max_length=128, write_only=True)


class LoginRequestSerializer(serializers.Serializer):
    """Transport validation for POST /api/v1/auth/login/."""

    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=1, max_length=128, write_only=True)


class RefreshTokenRequestSerializer(serializers.Serializer):
    """Transport validation for POST /api/v1/auth/refresh/."""

    refresh_token = serializers.CharField(min_length=10, write_only=True)


class LogoutRequestSerializer(serializers.Serializer):
    """Transport validation for POST /api/v1/auth/logout/."""

    refresh_token = serializers.CharField(min_length=10, write_only=True)


class UserProfileResponseSerializer(serializers.Serializer):
    """Wire representation of an authenticated user account."""

    id = serializers.UUIDField(read_only=True)
    email = serializers.EmailField(read_only=True)
    full_name = serializers.CharField(read_only=True)
    role = serializers.ChoiceField(choices=[r.value for r in UserRole], read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    is_email_verified = serializers.BooleanField(read_only=True)


class ChangePasswordRequestSerializer(serializers.Serializer):
    """Validates a password change made while signed in."""

    current_password = serializers.CharField(max_length=128, write_only=True)
    new_password = serializers.CharField(max_length=128, write_only=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/auth/password-reset/."""

    email = serializers.EmailField(max_length=255)


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/auth/password-reset/confirm/."""

    token = serializers.CharField(max_length=300, write_only=True)
    new_password = serializers.CharField(max_length=128, write_only=True)


class EmailVerificationSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/auth/email/verify/."""

    token = serializers.CharField(max_length=600, write_only=True)


class AuthTokensResponseSerializer(serializers.Serializer):
    """Wire representation of an access/refresh JWT pair."""

    access_token = serializers.CharField(read_only=True)
    refresh_token = serializers.CharField(read_only=True)


class AuthSessionResponseSerializer(serializers.Serializer):
    """Combined user profile and issued JWT pair."""

    user = UserProfileResponseSerializer(read_only=True)
    tokens = AuthTokensResponseSerializer(read_only=True)


class PortalAccessProbeResponseSerializer(serializers.Serializer):
    """Wire representation of RBAC portal probe result."""

    portal = serializers.CharField(read_only=True)
    granted = serializers.BooleanField(read_only=True)


class CreateShippingAddressRequestSerializer(serializers.Serializer):
    """Input payload for POST /api/v1/auth/addresses/."""

    label = serializers.CharField(required=False, allow_blank=True, max_length=60, default="Home")
    recipient_name = serializers.CharField(min_length=2, max_length=120)
    phone = serializers.CharField(min_length=8, max_length=32)
    address_line = serializers.CharField(min_length=5, max_length=300)
    district = serializers.CharField(required=False, allow_blank=True, max_length=100, default="")
    province = serializers.CharField(min_length=2, max_length=100)
    postal_code = serializers.CharField(min_length=4, max_length=20)
    is_default = serializers.BooleanField(required=False, default=False)


class UpdateShippingAddressRequestSerializer(serializers.Serializer):
    """Partial update payload for PATCH /api/v1/auth/addresses/<id>/."""

    label = serializers.CharField(required=False, max_length=60)
    recipient_name = serializers.CharField(required=False, min_length=2, max_length=120)
    phone = serializers.CharField(required=False, min_length=8, max_length=32)
    address_line = serializers.CharField(required=False, min_length=5, max_length=300)
    district = serializers.CharField(required=False, allow_blank=True, max_length=100)
    province = serializers.CharField(required=False, min_length=2, max_length=100)
    postal_code = serializers.CharField(required=False, min_length=4, max_length=20)
    is_default = serializers.BooleanField(required=False)


class SavedShippingAddressResponseSerializer(serializers.Serializer):
    """Wire representation of a saved shipping address."""

    id = serializers.UUIDField(read_only=True)
    label = serializers.CharField(read_only=True)
    recipient_name = serializers.CharField(read_only=True)
    phone = serializers.CharField(read_only=True)
    address_line = serializers.CharField(read_only=True)
    district = serializers.CharField(read_only=True)
    province = serializers.CharField(read_only=True)
    postal_code = serializers.CharField(read_only=True)
    is_default = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

