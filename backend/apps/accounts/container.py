"""Dependency Injection composition container for the accounts bounded context."""

from uuid import UUID

from apps.accounts.application.use_cases.addresses import (
    CreateUserAddressUseCase,
    DeleteUserAddressUseCase,
    GetUserDisplayNamesQuery,
    ListUserAddressesQuery,
    UpdateUserAddressUseCase,
)
from apps.accounts.application.use_cases.get_current_user import GetCurrentUserQuery
from apps.accounts.application.use_cases.login_user import LoginUserUseCase
from apps.accounts.application.use_cases.logout_user import LogoutUserUseCase
from apps.accounts.application.use_cases.promote_to_seller import PromoteUserToSellerUseCase
from apps.accounts.application.use_cases.refresh_session import RefreshSessionUseCase
from apps.accounts.application.use_cases.register_customer import RegisterCustomerUseCase
from apps.accounts.domain.value_objects import UserRole
from apps.accounts.infrastructure.persistence.repositories import (
    DjangoAddressRepository,
    DjangoUserRepository,
)
from apps.accounts.infrastructure.security.jwt_token_service import SimpleJwtTokenService
from apps.accounts.infrastructure.security.password_policy import DjangoPasswordPolicy
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class AccountsContainer:
    """Factory wiring concrete infrastructure adapters into accounts use cases."""

    @staticmethod
    def register_customer_use_case() -> RegisterCustomerUseCase:
        user_repo = DjangoUserRepository()
        return RegisterCustomerUseCase(
            uow=DjangoUnitOfWork(),
            user_repo=user_repo,
            token_service=SimpleJwtTokenService(user_repo=user_repo),
            password_policy=DjangoPasswordPolicy(),
        )

    @staticmethod
    def login_user_use_case() -> LoginUserUseCase:
        user_repo = DjangoUserRepository()
        return LoginUserUseCase(
            user_repo=user_repo,
            token_service=SimpleJwtTokenService(user_repo=user_repo),
        )

    @staticmethod
    def refresh_session_use_case() -> RefreshSessionUseCase:
        user_repo = DjangoUserRepository()
        return RefreshSessionUseCase(
            token_service=SimpleJwtTokenService(user_repo=user_repo),
        )

    @staticmethod
    def logout_user_use_case() -> LogoutUserUseCase:
        user_repo = DjangoUserRepository()
        return LogoutUserUseCase(
            token_service=SimpleJwtTokenService(user_repo=user_repo),
        )

    @staticmethod
    def get_current_user_query() -> GetCurrentUserQuery:
        return GetCurrentUserQuery(user_repo=DjangoUserRepository())

    @staticmethod
    def promote_to_seller_use_case() -> PromoteUserToSellerUseCase:
        return PromoteUserToSellerUseCase(user_repo=DjangoUserRepository())

    @staticmethod
    def assign_platform_role(*, user_id: UUID, role: UserRole) -> None:
        with DjangoUnitOfWork():
            DjangoUserRepository().update_role(user_id=user_id, role=role)

    @staticmethod
    def get_user_display_names_query() -> GetUserDisplayNamesQuery:
        return GetUserDisplayNamesQuery(user_repo=DjangoUserRepository())

    @staticmethod
    def list_user_addresses_query() -> ListUserAddressesQuery:
        return ListUserAddressesQuery(address_repo=DjangoAddressRepository())

    @staticmethod
    def create_user_address_use_case() -> CreateUserAddressUseCase:
        return CreateUserAddressUseCase(
            uow=DjangoUnitOfWork(),
            address_repo=DjangoAddressRepository(),
        )

    @staticmethod
    def update_user_address_use_case() -> UpdateUserAddressUseCase:
        return UpdateUserAddressUseCase(
            uow=DjangoUnitOfWork(),
            address_repo=DjangoAddressRepository(),
        )

    @staticmethod
    def delete_user_address_use_case() -> DeleteUserAddressUseCase:
        return DeleteUserAddressUseCase(
            uow=DjangoUnitOfWork(),
            address_repo=DjangoAddressRepository(),
        )
