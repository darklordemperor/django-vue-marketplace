"""Use cases for coupon administration and live buyer cart discount previews."""

from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from apps.orders.application.dto import (
    CouponPreviewResult,
    CouponResult,
    CreateCouponCommand,
)
from apps.orders.application.ports import OrderCartPort, OrderCatalogPort, OrderVendorPort
from apps.orders.domain.entities import allocate_discount_across_sub_orders
from apps.orders.domain.exceptions import EmptyCheckoutError, OrderSkuUnavailableError
from apps.orders.domain.repositories import CouponRepository
from apps.orders.domain.value_objects import CouponDiscountType
from shared_kernel.application.unit_of_work import AbstractUnitOfWork
from shared_kernel.domain.exceptions import ValidationDomainError


class PreviewCartCouponUseCase:
    """Calculates exact satang discount for a promo code against the buyer's current cart."""

    def __init__(
        self,
        *,
        coupon_repo: CouponRepository,
        cart_port: OrderCartPort,
        catalog_port: OrderCatalogPort,
        vendor_port: OrderVendorPort,
    ) -> None:
        self._coupon_repo = coupon_repo
        self._cart_port = cart_port
        self._catalog_port = catalog_port
        self._vendor_port = vendor_port

    def execute(self, *, buyer_user_id: UUID, coupon_code: str) -> CouponPreviewResult:
        cleaned = coupon_code.strip().upper()
        if not cleaned:
            raise ValidationDomainError("Please enter a coupon code.")
        coupon = self._coupon_repo.get_by_code(cleaned)
        if coupon is None:
            raise ValidationDomainError(f"Coupon '{cleaned}' does not exist.")

        cart_quantities = self._cart_port.get_cart_quantities(buyer_user_id)
        if not cart_quantities:
            raise EmptyCheckoutError()
        sku_map = self._catalog_port.get_sellable_skus(set(cart_quantities.keys()))
        sub_subtotals: dict[UUID, int] = defaultdict(int)
        for sku_id, qty in cart_quantities.items():
            meta = sku_map.get(sku_id)
            if meta is None:
                raise OrderSkuUnavailableError(sku_id)
            sub_subtotals[meta.store_id] += meta.unit_price_satang * qty

        discount_satang, _ = allocate_discount_across_sub_orders(
            sub_subtotals=dict(sub_subtotals),
            coupon=coupon,
            now=datetime.now(UTC),
        )
        subtotal_satang = sum(sub_subtotals.values())
        shipping_fee_satang = sum(
            self._vendor_port.quote_shipping_fees(dict(sub_subtotals)).values()
        )
        return CouponPreviewResult(
            coupon_code=coupon.code,
            subtotal_satang=subtotal_satang,
            discount_satang=discount_satang,
            shipping_fee_satang=shipping_fee_satang,
            final_total_satang=max(1, subtotal_satang - discount_satang) + shipping_fee_satang,
        )


class ListCouponsQuery:
    """Admin query listing all promo codes."""

    def __init__(self, *, coupon_repo: CouponRepository) -> None:
        self._coupon_repo = coupon_repo

    def execute(self) -> tuple[CouponResult, ...]:
        return tuple(CouponResult.from_entity(c) for c in self._coupon_repo.list_coupons())


class CreateCouponUseCase:
    """Admin use case creating a new platform or store-specific promo code."""

    def __init__(
        self,
        *,
        uow: AbstractUnitOfWork,
        coupon_repo: CouponRepository,
    ) -> None:
        self._uow = uow
        self._coupon_repo = coupon_repo

    def execute(self, cmd: CreateCouponCommand) -> CouponResult:
        cleaned_code = cmd.code.strip().upper()
        if len(cleaned_code) < 3 or len(cleaned_code) > 40:
            raise ValidationDomainError("Coupon code must be 3-40 characters.")
        if cmd.discount_value <= 0:
            raise ValidationDomainError("Discount value must be positive.")
        if cmd.discount_type == CouponDiscountType.PERCENTAGE and cmd.discount_value > 90:
            raise ValidationDomainError("Percentage discount cannot exceed 90%.")
        if cmd.max_uses < 1:
            raise ValidationDomainError("max_uses must be at least 1.")

        with self._uow:
            created = self._coupon_repo.create_coupon(
                code=cleaned_code,
                discount_type=cmd.discount_type,
                discount_value=cmd.discount_value,
                store_id=cmd.store_id,
                min_order_satang=max(0, cmd.min_order_satang),
                max_uses=cmd.max_uses,
                expires_at=cmd.expires_at,
            )
        return CouponResult.from_entity(created)
