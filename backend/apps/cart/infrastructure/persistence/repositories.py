"""PostgreSQL 18 Django ORM implementation of CartRepository."""

from uuid import UUID

from apps.cart.domain.entities import Cart
from apps.cart.infrastructure.persistence.mappers import CartMapper
from apps.cart.infrastructure.persistence.models import CartItemModel, CartModel


class DjangoCartRepository:
    """Concrete CartRepository backed by PostgreSQL 18."""

    @staticmethod
    def _load_cart(user_id: UUID) -> CartModel:
        cart_rec, _ = CartModel.objects.get_or_create(user_id=user_id)
        loaded: CartModel = CartModel.objects.prefetch_related("items").get(id=cart_rec.id)
        return loaded

    def get_or_create_for_user(self, user_id: UUID) -> Cart:
        return CartMapper.cart_to_domain(self._load_cart(user_id))

    def lock_for_user(self, user_id: UUID) -> None:
        cart_rec, _ = CartModel.objects.get_or_create(user_id=user_id)
        CartModel.objects.select_for_update(no_key=True).get(id=cart_rec.id)

    def upsert_item(self, *, user_id: UUID, sku_id: UUID, quantity: int) -> Cart:
        cart_rec, _ = CartModel.objects.get_or_create(user_id=user_id)
        CartItemModel.objects.update_or_create(
            cart=cart_rec,
            sku_id=sku_id,
            defaults={"quantity": quantity},
        )
        reloaded = CartModel.objects.prefetch_related("items").get(id=cart_rec.id)
        return CartMapper.cart_to_domain(reloaded)

    def remove_item(self, *, user_id: UUID, sku_id: UUID) -> Cart:
        cart_rec, _ = CartModel.objects.get_or_create(user_id=user_id)
        CartItemModel.objects.filter(cart=cart_rec, sku_id=sku_id).delete()
        reloaded = CartModel.objects.prefetch_related("items").get(id=cart_rec.id)
        return CartMapper.cart_to_domain(reloaded)

    def replace_items(self, *, user_id: UUID, quantities: dict[UUID, int]) -> Cart:
        cart_rec, _ = CartModel.objects.get_or_create(user_id=user_id)
        CartItemModel.objects.filter(cart=cart_rec).delete()
        if quantities:
            CartItemModel.objects.bulk_create(
                [
                    CartItemModel(cart=cart_rec, sku_id=sid, quantity=qty)
                    for sid, qty in quantities.items()
                    if qty > 0
                ]
            )
        reloaded = CartModel.objects.prefetch_related("items").get(id=cart_rec.id)
        return CartMapper.cart_to_domain(reloaded)

    def clear_cart(self, *, user_id: UUID) -> None:
        CartItemModel.objects.filter(cart__user_id=user_id).delete()
