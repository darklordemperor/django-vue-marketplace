"""Cross-module adapters for reviews calling orders and accounts containers."""

from uuid import UUID


class ReviewPurchaseVerificationAdapter:
    """Checks delivered sub-order eligibility via OrdersContainer (zero infrastructure coupling)."""

    def find_delivered_sub_order_for_product(
        self,
        *,
        buyer_user_id: UUID,
        product_id: UUID,
    ) -> UUID | None:
        from apps.catalog.container import CatalogContainer
        from apps.orders.container import OrdersContainer

        product = CatalogContainer.get_product_sku_ids_query().execute(product_id)
        if not product:
            return None
        return OrdersContainer.find_delivered_sub_order_for_skus_query().execute(
            buyer_user_id=buyer_user_id,
            sku_ids=product,
        )


class ReviewBuyerNameAdapter:
    """Batched buyer display name lookup via AccountsContainer."""

    def get_display_names(self, user_ids: set[UUID]) -> dict[UUID, str]:
        if not user_ids:
            return {}
        from apps.accounts.container import AccountsContainer

        return AccountsContainer.get_user_display_names_query().execute(user_ids)
