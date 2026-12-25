"""DI container for the orders bounded context."""

from datetime import datetime
from uuid import UUID

from apps.orders.application.promotion_release import PromotionReleaser
from apps.orders.application.use_cases.coupons import (
    CreateCouponUseCase,
    ListCouponsQuery,
    PreviewCartCouponUseCase,
)
from apps.orders.application.use_cases.disputes import (
    AdminResolveDisputeUseCase,
    ListAdminDisputesQuery,
    ListBuyerDisputesQuery,
    ListSellerDisputesQuery,
    OpenDisputeUseCase,
    SellerRespondDisputeUseCase,
)
from apps.orders.application.use_cases.expire_and_analytics import (
    ExpireOverdueUnpaidOrdersUseCase,
    GetPlatformAdminAnalyticsQuery,
    GetSellerDashboardAnalyticsQuery,
)
from apps.orders.application.use_cases.order_lifecycle import (
    AdvanceSubOrderFulfillmentUseCase,
    CancelBuyerSubOrderUseCase,
    CancelUnpaidOrderUseCase,
    ConfirmReceiptUseCase,
    FindDeliveredSubOrderForSkusQuery,
    GetBuyerOrderDetailQuery,
    GetOrderForPaymentQuery,
    ListBuyerOrdersQuery,
    ListSellerSubOrdersQuery,
    MarkOrderPaidUseCase,
    PageSellerSubOrdersQuery,
    RefundPaidOrderUseCase,
)
from apps.orders.application.use_cases.place_order import PlaceOrderUseCase
from apps.orders.infrastructure.adapters.module_adapters import (
    OrderCartAdapter,
    OrderCatalogAdapter,
    OrderFlashSaleAdapter,
    OrderInventoryAdapter,
    OrderNotificationAdapter,
    OrderPaymentRefundAdapter,
    OrderPayoutAdapter,
    OrderVendorAdapter,
)
from apps.orders.infrastructure.persistence.dispute_repository import DjangoDisputeRepository
from apps.orders.infrastructure.persistence.repositories import (
    DjangoCouponRepository,
    DjangoOrderRepository,
)
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class OrdersContainer:
    """Factory wiring infrastructure adapters into orders use cases & queries."""

    @staticmethod
    def _promotion_releaser() -> PromotionReleaser:
        return PromotionReleaser(
            flash_sale_port=OrderFlashSaleAdapter(),
            coupon_repo=DjangoCouponRepository(),
        )

    @staticmethod
    def place_order_use_case() -> PlaceOrderUseCase:
        return PlaceOrderUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            cart_port=OrderCartAdapter(),
            catalog_port=OrderCatalogAdapter(),
            inventory_port=OrderInventoryAdapter(),
            vendor_port=OrderVendorAdapter(),
            coupon_repo=DjangoCouponRepository(),
            flash_sale_port=OrderFlashSaleAdapter(),
        )

    @staticmethod
    def cancel_unpaid_order_use_case() -> CancelUnpaidOrderUseCase:
        return CancelUnpaidOrderUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            inventory_port=OrderInventoryAdapter(),
            promotions=OrdersContainer._promotion_releaser(),
        )

    @staticmethod
    def cancel_buyer_sub_order_use_case() -> CancelBuyerSubOrderUseCase:
        return CancelBuyerSubOrderUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            inventory_port=OrderInventoryAdapter(),
            payment_refund_port=OrderPaymentRefundAdapter(),
            promotions=OrdersContainer._promotion_releaser(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def confirm_receipt_use_case() -> ConfirmReceiptUseCase:
        return ConfirmReceiptUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
            payout_port=OrderPayoutAdapter(),
            dispute_repo=DjangoDisputeRepository(),
        )

    @staticmethod
    def mark_order_paid_use_case() -> MarkOrderPaidUseCase:
        return MarkOrderPaidUseCase(
            order_repo=DjangoOrderRepository(),
            inventory_port=OrderInventoryAdapter(),
            notification_port=OrderNotificationAdapter(),
        )

    @staticmethod
    def refund_paid_order_use_case() -> RefundPaidOrderUseCase:
        return RefundPaidOrderUseCase(
            order_repo=DjangoOrderRepository(),
            inventory_port=OrderInventoryAdapter(),
            promotions=OrdersContainer._promotion_releaser(),
        )

    @staticmethod
    def advance_sub_order_fulfillment_use_case() -> AdvanceSubOrderFulfillmentUseCase:
        return AdvanceSubOrderFulfillmentUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
            payout_port=OrderPayoutAdapter(),
            dispute_repo=DjangoDisputeRepository(),
            notification_port=OrderNotificationAdapter(),
        )

    @staticmethod
    def list_buyer_orders_query() -> ListBuyerOrdersQuery:
        return ListBuyerOrdersQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def get_buyer_order_detail_query() -> GetBuyerOrderDetailQuery:
        return GetBuyerOrderDetailQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def get_order_for_payment_query() -> GetOrderForPaymentQuery:
        return GetOrderForPaymentQuery(order_repo=DjangoOrderRepository())

    @staticmethod
    def find_delivered_sub_order_for_skus_query() -> FindDeliveredSubOrderForSkusQuery:
        return FindDeliveredSubOrderForSkusQuery(order_repo=DjangoOrderRepository())

    @staticmethod
    def list_seller_sub_orders_query() -> ListSellerSubOrdersQuery:
        return ListSellerSubOrdersQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def page_seller_sub_orders_query() -> PageSellerSubOrdersQuery:
        return PageSellerSubOrdersQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def preview_cart_coupon_use_case() -> PreviewCartCouponUseCase:
        return PreviewCartCouponUseCase(
            coupon_repo=DjangoCouponRepository(),
            cart_port=OrderCartAdapter(),
            catalog_port=OrderCatalogAdapter(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def list_coupons_query() -> ListCouponsQuery:
        return ListCouponsQuery(coupon_repo=DjangoCouponRepository())

    @staticmethod
    def create_coupon_use_case() -> CreateCouponUseCase:
        return CreateCouponUseCase(
            uow=DjangoUnitOfWork(),
            coupon_repo=DjangoCouponRepository(),
        )

    @staticmethod
    def expire_overdue_orders_use_case() -> ExpireOverdueUnpaidOrdersUseCase:
        return ExpireOverdueUnpaidOrdersUseCase(
            uow_factory=DjangoUnitOfWork,
            order_repo=DjangoOrderRepository(),
            inventory_port=OrderInventoryAdapter(),
            promotions=OrdersContainer._promotion_releaser(),
        )

    @staticmethod
    def get_seller_analytics_query() -> GetSellerDashboardAnalyticsQuery:
        return GetSellerDashboardAnalyticsQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
            inventory_port=OrderInventoryAdapter(),
        )

    @staticmethod
    def get_platform_admin_analytics_query() -> GetPlatformAdminAnalyticsQuery:
        return GetPlatformAdminAnalyticsQuery(
            order_repo=DjangoOrderRepository(),
            vendor_port=OrderVendorAdapter(),
            catalog_port=OrderCatalogAdapter(),
        )

    @staticmethod
    def backdate_orders_expiry(*, order_ids: tuple[UUID, ...], expires_at: datetime) -> int:
        return DjangoOrderRepository().backdate_reservation_expiry(
            order_ids=order_ids,
            expires_at=expires_at,
        )

    @staticmethod
    def open_dispute_use_case() -> OpenDisputeUseCase:
        return OpenDisputeUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            dispute_repo=DjangoDisputeRepository(),
            payout_port=OrderPayoutAdapter(),
        )

    @staticmethod
    def seller_respond_dispute_use_case() -> SellerRespondDisputeUseCase:
        return SellerRespondDisputeUseCase(
            uow=DjangoUnitOfWork(),
            dispute_repo=DjangoDisputeRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def admin_resolve_dispute_use_case() -> AdminResolveDisputeUseCase:
        return AdminResolveDisputeUseCase(
            uow=DjangoUnitOfWork(),
            order_repo=DjangoOrderRepository(),
            dispute_repo=DjangoDisputeRepository(),
            inventory_port=OrderInventoryAdapter(),
            payment_refund_port=OrderPaymentRefundAdapter(),
            payout_port=OrderPayoutAdapter(),
            notification_port=OrderNotificationAdapter(),
        )

    @staticmethod
    def list_buyer_disputes_query() -> ListBuyerDisputesQuery:
        return ListBuyerDisputesQuery(dispute_repo=DjangoDisputeRepository())

    @staticmethod
    def list_seller_disputes_query() -> ListSellerDisputesQuery:
        return ListSellerDisputesQuery(
            dispute_repo=DjangoDisputeRepository(),
            vendor_port=OrderVendorAdapter(),
        )

    @staticmethod
    def list_admin_disputes_query() -> ListAdminDisputesQuery:
        return ListAdminDisputesQuery(dispute_repo=DjangoDisputeRepository())
