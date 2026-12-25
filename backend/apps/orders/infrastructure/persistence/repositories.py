"""PostgreSQL 18 Django ORM implementation of OrderRepository (N+1 safe)."""

from datetime import datetime
from uuid import UUID

from django.db import IntegrityError, models

from apps.orders.domain.entities import Coupon, Order, SellerSubOrder
from apps.orders.domain.exceptions import OrderNotFoundError, SubOrderNotFoundError
from apps.orders.domain.repositories import (
    NewSubOrderSpec,
    PlatformOrderMetrics,
    SellerSubOrderMetrics,
)
from apps.orders.domain.value_objects import (
    CLOSED_FULFILLMENT_STATUSES,
    CouponDiscountType,
    FulfillmentStatus,
    OrderStatus,
    ShippingAddressSnapshot,
)
from apps.orders.infrastructure.persistence.mappers import OrderMapper
from apps.orders.infrastructure.persistence.models import (
    CouponModel,
    OrderItemModel,
    OrderModel,
    SellerSubOrderModel,
)
from shared_kernel.domain.exceptions import ConflictDomainError, NotFoundDomainError


class DjangoOrderRepository:
    """Concrete OrderRepository using prefetch_related across sub_orders & items."""

    @staticmethod
    def _order_queryset() -> models.QuerySet[OrderModel]:
        return OrderModel.objects.prefetch_related(
            models.Prefetch(
                "sub_orders",
                queryset=SellerSubOrderModel.objects.select_related("order").prefetch_related(
                    "items"
                ),
            )
        )

    @staticmethod
    def _sub_order_queryset() -> models.QuerySet[SellerSubOrderModel]:
        return SellerSubOrderModel.objects.select_related("order").prefetch_related("items")

    def get_by_idempotency_key(
        self,
        *,
        buyer_user_id: UUID,
        idempotency_key: str,
    ) -> Order | None:
        record = (
            self._order_queryset()
            .filter(buyer_user_id=buyer_user_id, idempotency_key=idempotency_key)
            .first()
        )
        return OrderMapper.order_to_domain(record) if record is not None else None

    def get_by_id(self, order_id: UUID) -> Order | None:
        record = self._order_queryset().filter(id=order_id).first()
        return OrderMapper.order_to_domain(record) if record is not None else None

    def get_for_update(self, order_id: UUID) -> Order | None:
        locked = OrderModel.objects.select_for_update().filter(id=order_id).first()
        if locked is None:
            return None
        # Sellers lock only their sub-order, so lock those too: otherwise a shipment could go
        # out between reading its status here and refunding or cancelling it
        list(
            SellerSubOrderModel.objects.select_for_update()
            .filter(order_id=locked.id)
            .order_by("id")
            .values_list("id")
        )
        reloaded = self._order_queryset().get(id=locked.id)
        return OrderMapper.order_to_domain(reloaded)

    def create_split_order(
        self,
        *,
        order_id: UUID,
        order_number: str,
        buyer_user_id: UUID,
        total_satang: int,
        currency: str,
        shipping_address: ShippingAddressSnapshot,
        idempotency_key: str,
        reservation_expires_at: datetime,
        sub_orders: tuple[NewSubOrderSpec, ...],
        coupon_code: str = "",
        discount_satang: int = 0,
    ) -> Order:
        order_rec = OrderModel.objects.create(
            id=order_id,
            order_number=order_number,
            buyer_user_id=buyer_user_id,
            status=OrderStatus.PENDING_PAYMENT.value,
            total_satang=total_satang,
            coupon_code=coupon_code,
            discount_satang=discount_satang,
            currency=currency,
            shipping_address=OrderMapper.address_to_json(shipping_address),
            idempotency_key=idempotency_key,
            reservation_expires_at=reservation_expires_at,
        )
        for sub_spec in sub_orders:
            sub_rec = SellerSubOrderModel.objects.create(
                order=order_rec,
                store_id=sub_spec.store_id,
                store_name=sub_spec.store_name,
                fulfillment_status=FulfillmentStatus.AWAITING_PAYMENT.value,
                subtotal_satang=sub_spec.subtotal_satang,
                discount_satang=sub_spec.discount_satang,
                shipping_fee_satang=sub_spec.shipping_fee_satang,
            )
            OrderItemModel.objects.bulk_create(
                [
                    OrderItemModel(
                        sub_order=sub_rec,
                        sku_id=item.sku_id,
                        product_name=item.product_name,
                        sku_code=item.sku_code,
                        variant_attributes=item.variant_attributes,
                        unit_price_satang=item.unit_price_satang,
                        quantity=item.quantity,
                        line_total_satang=item.line_total_satang,
                        flash_sale_item_id=item.flash_sale_item_id,
                    )
                    for item in sub_spec.items
                ]
            )
        reloaded = self._order_queryset().get(id=order_rec.id)
        return OrderMapper.order_to_domain(reloaded)

    def update_order_and_open_sub_statuses(
        self,
        *,
        order_id: UUID,
        order_status: OrderStatus,
        sub_order_status: FulfillmentStatus,
    ) -> Order:
        updated = OrderModel.objects.filter(id=order_id).update(status=order_status.value)
        if updated == 0:
            raise OrderNotFoundError()
        SellerSubOrderModel.objects.filter(order_id=order_id).exclude(
            fulfillment_status__in=[s.value for s in CLOSED_FULFILLMENT_STATUSES]
        ).update(fulfillment_status=sub_order_status.value)
        reloaded = self._order_queryset().get(id=order_id)
        return OrderMapper.order_to_domain(reloaded)

    def update_single_sub_order_and_parent(
        self,
        *,
        order_id: UUID,
        sub_order_id: UUID,
        sub_order_status: FulfillmentStatus,
        parent_order_status: OrderStatus,
        new_parent_total_satang: int | None = None,
    ) -> Order:
        updated_sub = SellerSubOrderModel.objects.filter(
            id=sub_order_id,
            order_id=order_id,
        ).update(fulfillment_status=sub_order_status.value)
        if updated_sub == 0:
            raise SubOrderNotFoundError()

        order_fields: dict[str, object] = {"status": parent_order_status.value}
        if new_parent_total_satang is not None and new_parent_total_satang > 0:
            order_fields["total_satang"] = new_parent_total_satang
        OrderModel.objects.filter(id=order_id).update(**order_fields)
        reloaded = self._order_queryset().get(id=order_id)
        return OrderMapper.order_to_domain(reloaded)

    def find_delivered_sub_order_for_skus(
        self,
        *,
        buyer_user_id: UUID,
        sku_ids: set[UUID],
    ) -> UUID | None:
        if not sku_ids:
            return None
        found: UUID | None = (
            SellerSubOrderModel.objects.filter(
                order__buyer_user_id=buyer_user_id,
                fulfillment_status=FulfillmentStatus.DELIVERED.value,
                items__sku_id__in=sku_ids,
            )
            .values_list("id", flat=True)
            .first()
        )
        return found

    def page_for_buyer(
        self,
        buyer_user_id: UUID,
        *,
        offset: int,
        limit: int,
    ) -> tuple[tuple[Order, ...], int]:
        qs = self._order_queryset().filter(buyer_user_id=buyer_user_id)
        total = qs.count()
        # "-id" breaks created_at ties so no order repeats or disappears between pages
        rows = qs.order_by("-created_at", "-id")[offset : offset + limit]
        return tuple(OrderMapper.order_to_domain(rec) for rec in rows), total

    def get_sub_order_for_update(self, sub_order_id: UUID) -> SellerSubOrder | None:
        locked = (
            SellerSubOrderModel.objects.select_for_update().filter(id=sub_order_id).first()
        )
        if locked is None:
            return None
        reloaded = self._sub_order_queryset().get(id=locked.id)
        return OrderMapper.sub_order_to_domain(reloaded)

    def save_sub_order_fulfillment(self, sub_order: SellerSubOrder) -> SellerSubOrder:
        updated = SellerSubOrderModel.objects.filter(id=sub_order.id).update(
            fulfillment_status=sub_order.fulfillment_status.value,
            tracking_number=sub_order.tracking_number,
            shipped_at=sub_order.shipped_at,
            delivered_at=sub_order.delivered_at,
            receipt_confirmed_at=sub_order.receipt_confirmed_at,
        )
        if updated == 0:
            raise SubOrderNotFoundError()
        reloaded = self._sub_order_queryset().get(id=sub_order.id)
        return OrderMapper.sub_order_to_domain(reloaded)

    def list_sub_orders_for_store(self, store_id: UUID) -> tuple[SellerSubOrder, ...]:
        qs = self._sub_order_queryset().filter(store_id=store_id).order_by("-created_at")
        return tuple(OrderMapper.sub_order_to_domain(rec) for rec in qs)

    def page_sub_orders_for_store(
        self,
        store_id: UUID,
        *,
        offset: int,
        limit: int,
    ) -> tuple[tuple[SellerSubOrder, ...], int]:
        qs = self._sub_order_queryset().filter(store_id=store_id)
        total = qs.count()
        rows = qs.order_by("-created_at", "-id")[offset : offset + limit]
        return tuple(OrderMapper.sub_order_to_domain(rec) for rec in rows), total

    def list_expired_unpaid_order_ids(
        self,
        *,
        reference_time: datetime,
        limit: int = 100,
    ) -> tuple[UUID, ...]:
        ids = (
            OrderModel.objects.filter(
                status=OrderStatus.PENDING_PAYMENT.value,
                reservation_expires_at__lte=reference_time,
            )
            .order_by("reservation_expires_at")
            .values_list("id", flat=True)[:limit]
        )
        return tuple(ids)

    def get_seller_sub_order_metrics(self, store_id: UUID) -> SellerSubOrderMetrics:
        settled_statuses = [
            FulfillmentStatus.PROCESSING.value,
            FulfillmentStatus.PACKED.value,
            FulfillmentStatus.SHIPPED.value,
            FulfillmentStatus.DELIVERED.value,
        ]
        agg = SellerSubOrderModel.objects.filter(store_id=store_id).aggregate(
            gross_revenue=models.Sum(
                "subtotal_satang",
                filter=models.Q(fulfillment_status__in=settled_statuses),
            ),
            total=models.Count("id"),
            awaiting_fulfillment=models.Count(
                "id",
                filter=models.Q(
                    fulfillment_status__in=[
                        FulfillmentStatus.PROCESSING.value,
                        FulfillmentStatus.PACKED.value,
                    ]
                ),
            ),
            shipped=models.Count(
                "id",
                filter=models.Q(fulfillment_status=FulfillmentStatus.SHIPPED.value),
            ),
            delivered=models.Count(
                "id",
                filter=models.Q(fulfillment_status=FulfillmentStatus.DELIVERED.value),
            ),
            cancelled_or_refunded=models.Count(
                "id",
                filter=models.Q(
                    fulfillment_status__in=[
                        FulfillmentStatus.CANCELLED.value,
                        FulfillmentStatus.REFUNDED.value,
                    ]
                ),
            ),
        )
        return SellerSubOrderMetrics(
            gross_paid_revenue_satang=int(agg["gross_revenue"] or 0),
            total_sub_orders=int(agg["total"] or 0),
            awaiting_fulfillment_count=int(agg["awaiting_fulfillment"] or 0),
            shipped_count=int(agg["shipped"] or 0),
            delivered_count=int(agg["delivered"] or 0),
            cancelled_or_refunded_count=int(agg["cancelled_or_refunded"] or 0),
        )

    def get_platform_order_metrics(self, *, reference_time: datetime) -> PlatformOrderMetrics:
        agg = OrderModel.objects.aggregate(
            paid_gmv=models.Sum(
                "total_satang",
                filter=models.Q(status=OrderStatus.PAID.value),
            ),
            total=models.Count("id"),
            paid=models.Count("id", filter=models.Q(status=OrderStatus.PAID.value)),
            pending=models.Count(
                "id",
                filter=models.Q(status=OrderStatus.PENDING_PAYMENT.value),
            ),
            overdue=models.Count(
                "id",
                filter=models.Q(
                    status=OrderStatus.PENDING_PAYMENT.value,
                    reservation_expires_at__lte=reference_time,
                ),
            ),
            cancelled=models.Count(
                "id",
                filter=models.Q(status=OrderStatus.CANCELLED.value),
            ),
            refunded=models.Count(
                "id",
                filter=models.Q(status=OrderStatus.REFUNDED.value),
            ),
        )
        return PlatformOrderMetrics(
            paid_gmv_satang=int(agg["paid_gmv"] or 0),
            total_orders_count=int(agg["total"] or 0),
            paid_orders_count=int(agg["paid"] or 0),
            pending_payment_orders_count=int(agg["pending"] or 0),
            overdue_unpaid_orders_count=int(agg["overdue"] or 0),
            cancelled_orders_count=int(agg["cancelled"] or 0),
            refunded_orders_count=int(agg["refunded"] or 0),
        )

    def backdate_reservation_expiry(
        self,
        *,
        order_ids: tuple[UUID, ...],
        expires_at: datetime,
    ) -> int:
        if not order_ids:
            return 0
        return int(
            OrderModel.objects.filter(id__in=order_ids).update(
                reservation_expires_at=expires_at
            )
        )


class DjangoCouponRepository:
    """PostgreSQL 18 implementation of CouponRepository with row-level locks."""

    def get_by_code(self, code: str) -> Coupon | None:
        rec = CouponModel.objects.filter(code=code.strip().upper()).first()
        return OrderMapper.coupon_to_domain(rec) if rec is not None else None

    def get_for_update_by_code(self, code: str) -> Coupon | None:
        rec = CouponModel.objects.select_for_update().filter(code=code.strip().upper()).first()
        return OrderMapper.coupon_to_domain(rec) if rec is not None else None

    def increment_used_count(self, coupon_id: UUID) -> Coupon:
        rec = CouponModel.objects.select_for_update().filter(id=coupon_id).first()
        if rec is None:
            raise NotFoundDomainError("Coupon was not found.")
        rec.used_count += 1
        rec.save(update_fields=["used_count", "updated_at"])
        return OrderMapper.coupon_to_domain(rec)

    def decrement_used_count(self, code: str) -> None:
        CouponModel.objects.filter(code=code, used_count__gt=0).update(
            used_count=models.F("used_count") - 1
        )

    def list_coupons(self) -> tuple[Coupon, ...]:
        return tuple(
            OrderMapper.coupon_to_domain(rec)
            for rec in CouponModel.objects.order_by("-created_at")
        )

    def create_coupon(
        self,
        *,
        code: str,
        discount_type: CouponDiscountType,
        discount_value: int,
        store_id: UUID | None,
        min_order_satang: int,
        max_uses: int,
        expires_at: datetime | None,
    ) -> Coupon:
        try:
            rec = CouponModel.objects.create(
                code=code.strip().upper(),
                discount_type=discount_type.value,
                discount_value=discount_value,
                store_id=store_id,
                min_order_satang=min_order_satang,
                max_uses=max_uses,
                expires_at=expires_at,
                is_active=True,
            )
        except IntegrityError as exc:
            raise ConflictDomainError(
                f"Coupon code '{code.strip().upper()}' already exists."
            ) from exc
        return OrderMapper.coupon_to_domain(rec)
