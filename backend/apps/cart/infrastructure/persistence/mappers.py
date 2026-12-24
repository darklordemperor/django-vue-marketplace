"""ORM <-> Domain Entity mappers for Cart and CartItem."""

from apps.cart.domain.entities import Cart, CartItem
from apps.cart.infrastructure.persistence.models import CartItemModel, CartModel


class CartMapper:
    """Translates CartModel + prefetched CartItemModel rows into pure Cart entities."""

    @staticmethod
    def item_to_domain(record: CartItemModel) -> CartItem:
        return CartItem(
            id=record.id,
            sku_id=record.sku_id,
            quantity=record.quantity,
        )

    @staticmethod
    def cart_to_domain(record: CartModel) -> Cart:
        items = tuple(CartMapper.item_to_domain(i) for i in record.items.all())
        return Cart(
            id=record.id,
            user_id=record.user_id,
            items=items,
            updated_at=record.updated_at,
        )
