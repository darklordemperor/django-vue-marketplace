"""DRF APIViews for authentication, session lifecycle, and RBAC."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import BaseAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.application.dto import (
    LoginCommand,
    LogoutCommand,
    RefreshTokenCommand,
    RegisterCustomerCommand,
)
from apps.accounts.application.use_cases.addresses import (
    CreateAddressCommand,
    UpdateAddressCommand,
)
from apps.accounts.container import AccountsContainer
from apps.accounts.presentation.permissions import IsPlatformAdmin, IsSeller
from apps.accounts.presentation.serializers import (
    AuthSessionResponseSerializer,
    AuthTokensResponseSerializer,
    ChangePasswordRequestSerializer,
    CreateShippingAddressRequestSerializer,
    EmailVerificationSerializer,
    LoginRequestSerializer,
    LogoutRequestSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PortalAccessProbeResponseSerializer,
    RefreshTokenRequestSerializer,
    RegisterRequestSerializer,
    SavedShippingAddressResponseSerializer,
    UpdateShippingAddressRequestSerializer,
    UserProfileResponseSerializer,
)
from shared_kernel.presentation.throttling import EmailRateThrottle


class RegisterCustomerAPIView(APIView):
    """POST /api/v1/auth/register/ — Register a new customer account."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_register"

    @extend_schema(
        tags=["Auth"],
        summary="Register a new customer account",
        request=RegisterRequestSerializer,
        responses={201: AuthSessionResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = RegisterRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = RegisterCustomerCommand(**serializer.validated_data)
        result = AccountsContainer.register_customer_use_case().execute(cmd)
        return Response(
            AuthSessionResponseSerializer(result).data,
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    """POST /api/v1/auth/login/ — Authenticate with email & password."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_login"
    throttle_classes = [ScopedRateThrottle, EmailRateThrottle]

    @extend_schema(
        tags=["Auth"],
        summary="Sign in with email and password",
        request=LoginRequestSerializer,
        responses={200: AuthSessionResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = LoginCommand(**serializer.validated_data)
        result = AccountsContainer.login_user_use_case().execute(cmd)
        return Response(
            AuthSessionResponseSerializer(result).data,
            status=status.HTTP_200_OK,
        )


class RefreshTokenAPIView(APIView):
    """POST /api/v1/auth/refresh/ — Rotate refresh token for a new JWT pair."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_refresh"

    @extend_schema(
        tags=["Auth"],
        summary="Rotate refresh token and issue fresh JWT pair",
        request=RefreshTokenRequestSerializer,
        responses={200: AuthTokensResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = RefreshTokenRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = RefreshTokenCommand(**serializer.validated_data)
        tokens = AccountsContainer.refresh_session_use_case().execute(cmd)
        return Response(
            AuthTokensResponseSerializer(tokens).data,
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    """POST /api/v1/auth/logout/ — Revoke refresh token."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Auth"],
        summary="Revoke refresh token and end session",
        request=LogoutRequestSerializer,
        responses={204: None},
    )
    def post(self, request: Request) -> Response:
        serializer = LogoutRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = LogoutCommand(**serializer.validated_data)
        AccountsContainer.logout_user_use_case().execute(cmd)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordResetRequestAPIView(APIView):
    """POST /api/v1/auth/password-reset/ — Email a password reset link."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_password_reset"
    throttle_classes = [ScopedRateThrottle, EmailRateThrottle]

    @extend_schema(
        tags=["Auth"],
        summary="Email a password reset link (same answer whether or not the account exists)",
        request=PasswordResetRequestSerializer,
        responses={202: None},
    )
    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AccountsContainer.request_password_reset_use_case().execute(
            serializer.validated_data["email"]
        )
        return Response(status=status.HTTP_202_ACCEPTED)


class PasswordResetConfirmAPIView(APIView):
    """POST /api/v1/auth/password-reset/confirm/ — Choose a new password."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_login"

    @extend_schema(
        tags=["Auth"],
        summary="Set a new password with an emailed token and sign out every device",
        request=PasswordResetConfirmSerializer,
        responses={204: None},
    )
    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AccountsContainer.reset_password_use_case().execute(**serializer.validated_data)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangePasswordAPIView(APIView):
    """POST /api/v1/auth/password/change/ — Change the password while signed in."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "auth_password_change"

    @extend_schema(
        tags=["Auth"],
        summary="Change the password, sign out other devices, and get new tokens for this one",
        request=ChangePasswordRequestSerializer,
        responses={200: AuthTokensResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = ChangePasswordRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = AccountsContainer.change_password_use_case().execute(
            user_id=UUID(str(request.user.pk)), **serializer.validated_data
        )
        return Response(AuthTokensResponseSerializer(tokens).data, status=status.HTTP_200_OK)


class VerifyEmailAPIView(APIView):
    """POST /api/v1/auth/email/verify/ — Confirm an email address."""

    permission_classes = [AllowAny]
    authentication_classes: list[type[BaseAuthentication]] = []
    throttle_scope = "auth_login"

    @extend_schema(
        tags=["Auth"],
        summary="Confirm an email address with an emailed token",
        request=EmailVerificationSerializer,
        responses={204: None},
    )
    def post(self, request: Request) -> Response:
        serializer = EmailVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AccountsContainer.verify_email_use_case().execute(**serializer.validated_data)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ResendEmailVerificationAPIView(APIView):
    """POST /api/v1/auth/email/resend/ — Send the confirmation email again."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "auth_password_reset"

    @extend_schema(
        tags=["Auth"],
        summary="Send the confirmation email again",
        request=None,
        responses={202: None},
    )
    def post(self, request: Request) -> Response:
        AccountsContainer.resend_email_verification_use_case().execute(UUID(str(request.user.pk)))
        return Response(status=status.HTTP_202_ACCEPTED)


class CurrentUserMeAPIView(APIView):
    """GET /api/v1/auth/me/ — Fetch current authenticated user's profile."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Auth"],
        summary="Get current authenticated user profile",
        responses={200: UserProfileResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        actor_id = UUID(str(request.user.pk))
        profile = AccountsContainer.get_current_user_query().execute(actor_id)
        return Response(
            UserProfileResponseSerializer(profile).data,
            status=status.HTTP_200_OK,
        )


class SellerPortalAccessProbeAPIView(APIView):
    """GET /api/v1/auth/access/seller/ — Verify seller RBAC portal access."""

    permission_classes = [IsAuthenticated, IsSeller]

    @extend_schema(
        tags=["Auth"],
        summary="Verify Seller Portal RBAC permission",
        responses={200: PortalAccessProbeResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response({"portal": "seller", "granted": True}, status=status.HTTP_200_OK)


class AdminPortalAccessProbeAPIView(APIView):
    """GET /api/v1/auth/access/admin/ — Verify platform admin RBAC portal access."""

    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    @extend_schema(
        tags=["Auth"],
        summary="Verify Admin Portal RBAC permission",
        responses={200: PortalAccessProbeResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        return Response({"portal": "admin", "granted": True}, status=status.HTTP_200_OK)


class UserShippingAddressListCreateAPIView(APIView):
    """GET/POST /api/v1/auth/addresses/ — List or create saved shipping addresses."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Auth"],
        summary="List authenticated user's saved shipping addresses",
        responses={200: SavedShippingAddressResponseSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        rows = AccountsContainer.list_user_addresses_query().execute(UUID(str(request.user.pk)))
        return Response(
            SavedShippingAddressResponseSerializer(rows, many=True).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth"],
        summary="Create a saved shipping address (enforces one default per user)",
        request=CreateShippingAddressRequestSerializer,
        responses={201: SavedShippingAddressResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = CreateShippingAddressRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = CreateAddressCommand(
            user_id=UUID(str(request.user.pk)),
            **serializer.validated_data,
        )
        created = AccountsContainer.create_user_address_use_case().execute(cmd)
        return Response(
            SavedShippingAddressResponseSerializer(created).data,
            status=status.HTTP_201_CREATED,
        )


class UserShippingAddressDetailAPIView(APIView):
    """PATCH/DELETE /api/v1/auth/addresses/<address_id>/ — Update or remove saved address."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Auth"],
        summary="Update an owned shipping address or promote it to default",
        request=UpdateShippingAddressRequestSerializer,
        responses={200: SavedShippingAddressResponseSerializer},
    )
    def patch(self, request: Request, address_id: UUID) -> Response:
        serializer = UpdateShippingAddressRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = UpdateAddressCommand(
            user_id=UUID(str(request.user.pk)),
            address_id=address_id,
            **serializer.validated_data,
        )
        updated = AccountsContainer.update_user_address_use_case().execute(cmd)
        return Response(
            SavedShippingAddressResponseSerializer(updated).data,
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        tags=["Auth"],
        summary="Delete an owned shipping address",
        responses={204: None},
    )
    def delete(self, request: Request, address_id: UUID) -> Response:
        AccountsContainer.delete_user_address_use_case().execute(
            user_id=UUID(str(request.user.pk)),
            address_id=address_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
