"""DI container for the cart bounded context."""

from apps.cart.application.use_cases.cart_operations import (
    ClearCartUseCase,
    GetCartQuery,
    LockCartUseCase,
    MergeGuestCartUseCase,
    PreviewGuestCartQuery,
    RemoveCartItemUseCase,
    UpsertCartItemUseCase,
)
from apps.cart.infrastructure.adapters.catalog_adapter import CartCatalogAdapter
from apps.cart.infrastructure.adapters.shipping_adapter import CartShippingAdapter
from apps.cart.infrastructure.persistence.repositories import DjangoCartRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class CartContainer:
    """Factory wiring concrete adapters into cart use cases & queries."""

    @staticmethod
    def get_cart_query() -> GetCartQuery:
        return GetCartQuery(
            cart_repo=DjangoCartRepository(),
            catalog_port=CartCatalogAdapter(),
            shipping_port=CartShippingAdapter(),
        )

    @staticmethod
    def preview_guest_cart_query() -> PreviewGuestCartQuery:
        return PreviewGuestCartQuery(
            catalog_port=CartCatalogAdapter(),
            shipping_port=CartShippingAdapter(),
        )

    @staticmethod
    def upsert_cart_item_use_case() -> UpsertCartItemUseCase:
        return UpsertCartItemUseCase(
            uow=DjangoUnitOfWork(),
            cart_repo=DjangoCartRepository(),
            catalog_port=CartCatalogAdapter(),
            shipping_port=CartShippingAdapter(),
        )

    @staticmethod
    def remove_cart_item_use_case() -> RemoveCartItemUseCase:
        return RemoveCartItemUseCase(
            uow=DjangoUnitOfWork(),
            cart_repo=DjangoCartRepository(),
            catalog_port=CartCatalogAdapter(),
            shipping_port=CartShippingAdapter(),
        )

    @staticmethod
    def merge_guest_cart_use_case() -> MergeGuestCartUseCase:
        return MergeGuestCartUseCase(
            uow=DjangoUnitOfWork(),
            cart_repo=DjangoCartRepository(),
            catalog_port=CartCatalogAdapter(),
            shipping_port=CartShippingAdapter(),
        )

    @staticmethod
    def lock_cart_use_case() -> LockCartUseCase:
        return LockCartUseCase(cart_repo=DjangoCartRepository())

    @staticmethod
    def clear_cart_use_case() -> ClearCartUseCase:
        return ClearCartUseCase(cart_repo=DjangoCartRepository())
