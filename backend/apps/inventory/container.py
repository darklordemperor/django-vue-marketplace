"""DI container for the inventory bounded context."""

from apps.inventory.application.use_cases.adjust_stock import AdjustSellerStockUseCase
from apps.inventory.application.use_cases.provision_stock import (
    BulkProvisionStockUseCase,
    ProvisionInitialStockUseCase,
    RenameStockItemsUseCase,
)
from apps.inventory.application.use_cases.queries import (
    GetAvailableStockMapBySkuIdsQuery,
    GetStoreStockSummaryQuery,
    ListSellerSkuMovementsQuery,
    ListSellerStockItemsQuery,
)
from apps.inventory.application.use_cases.reservations import (
    CommitOrderStockUseCase,
    ReleaseOrderStockUseCase,
    ReserveOrderStockUseCase,
    RestockRefundedOrderUseCase,
)
from apps.inventory.infrastructure.adapters.low_stock_alert_adapter import LowStockAlertAdapter
from apps.inventory.infrastructure.adapters.restock_alert_adapter import StockRestockAlertAdapter
from apps.inventory.infrastructure.adapters.vendor_ownership_adapter import VendorOwnershipAdapter
from apps.inventory.infrastructure.persistence.repositories import DjangoInventoryRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class InventoryContainer:
    """Factory wiring concrete adapters into inventory use cases & queries."""

    @staticmethod
    def provision_initial_stock_use_case() -> ProvisionInitialStockUseCase:
        return ProvisionInitialStockUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def bulk_provision_stock_use_case() -> BulkProvisionStockUseCase:
        return BulkProvisionStockUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def rename_stock_items_use_case() -> RenameStockItemsUseCase:
        return RenameStockItemsUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def adjust_seller_stock_use_case() -> AdjustSellerStockUseCase:
        return AdjustSellerStockUseCase(
            uow=DjangoUnitOfWork(),
            inventory_repo=DjangoInventoryRepository(),
            vendor_port=VendorOwnershipAdapter(),
            restock_alert_port=StockRestockAlertAdapter(),
        )

    @staticmethod
    def get_available_stock_map_query() -> GetAvailableStockMapBySkuIdsQuery:
        return GetAvailableStockMapBySkuIdsQuery(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def list_seller_stock_items_query() -> ListSellerStockItemsQuery:
        return ListSellerStockItemsQuery(
            inventory_repo=DjangoInventoryRepository(),
            vendor_port=VendorOwnershipAdapter(),
        )

    @staticmethod
    def list_seller_sku_movements_query() -> ListSellerSkuMovementsQuery:
        return ListSellerSkuMovementsQuery(
            inventory_repo=DjangoInventoryRepository(),
            vendor_port=VendorOwnershipAdapter(),
        )

    @staticmethod
    def reserve_order_stock_use_case() -> ReserveOrderStockUseCase:
        return ReserveOrderStockUseCase(
            inventory_repo=DjangoInventoryRepository(),
            low_stock_port=LowStockAlertAdapter(),
        )

    @staticmethod
    def commit_order_stock_use_case() -> CommitOrderStockUseCase:
        return CommitOrderStockUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def release_order_stock_use_case() -> ReleaseOrderStockUseCase:
        return ReleaseOrderStockUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def restock_refunded_order_use_case() -> RestockRefundedOrderUseCase:
        return RestockRefundedOrderUseCase(inventory_repo=DjangoInventoryRepository())

    @staticmethod
    def get_store_stock_summary_query() -> GetStoreStockSummaryQuery:
        return GetStoreStockSummaryQuery(inventory_repo=DjangoInventoryRepository())
