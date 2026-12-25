import { HttpClient } from '@/core/http/http-client'
import { BrowserTokenStorage, type TokenStorage } from '@/core/http/token-storage'
import { AuthApiDataSource } from '@/features/auth/data/datasources/auth-api.datasource'
import { AccountRecoveryRepositoryImpl } from '@/features/auth/data/repositories/account-recovery.repository.impl'
import { AddressRepositoryImpl } from '@/features/auth/data/repositories/address.repository.impl'
import { AuthRepositoryImpl } from '@/features/auth/data/repositories/auth.repository.impl'
import type { AccountRecoveryRepository } from '@/features/auth/domain/repositories/account-recovery-repository'
import type { AddressRepository } from '@/features/auth/domain/repositories/address-repository'
import type { AuthRepository } from '@/features/auth/domain/repositories/auth-repository'
import { LoginUseCase } from '@/features/auth/domain/use-cases/login.use-case'
import { LogoutUseCase } from '@/features/auth/domain/use-cases/logout.use-case'
import { RegisterCustomerUseCase } from '@/features/auth/domain/use-cases/register-customer.use-case'
import { RestoreSessionUseCase } from '@/features/auth/domain/use-cases/restore-session.use-case'
import { CartRepositoryImpl } from '@/features/cart/data/repositories/cart.repository.impl'
import type { CartRepository } from '@/features/cart/domain/repositories/cart-repository'
import {
  LoadCartUseCase,
  MergeGuestCartOnAuthUseCase,
  SetCartItemQtyUseCase,
} from '@/features/cart/domain/use-cases/cart.use-cases'
import { CatalogApiDataSource } from '@/features/catalog/data/datasources/catalog-api.datasource'
import { CatalogRepositoryImpl } from '@/features/catalog/data/repositories/catalog.repository.impl'
import type { CatalogRepository } from '@/features/catalog/domain/repositories/catalog-repository'
import {
  CreateCategoryUseCase,
  CreateSellerProductUseCase,
  SearchCatalogUseCase,
  EditSellerProductUseCase,
  UpdateSellerProductStatusUseCase,
} from '@/features/catalog/domain/use-cases/catalog.use-cases'
import { InventoryRepositoryImpl } from '@/features/inventory/data/repositories/inventory.repository.impl'
import type { InventoryRepository } from '@/features/inventory/domain/repositories/inventory-repository'
import { AdjustSellerStockUseCase } from '@/features/inventory/domain/use-cases/adjust-stock.use-case'
import { NotificationRepositoryImpl } from '@/features/notifications/data/repositories/notification.repository.impl'
import type { NotificationRepository } from '@/features/notifications/domain/repositories/notification-repository'
import { OrderRepositoryImpl } from '@/features/orders/data/repositories/order.repository.impl'
import type { OrderRepository } from '@/features/orders/domain/repositories/order-repository'
import { AuditRepositoryImpl } from '@/features/audit/data/repositories/audit.repository.impl'
import type { AuditRepository } from '@/features/audit/domain/repositories/audit-repository'
import { PayoutRepositoryImpl } from '@/features/payouts/data/repositories/payout.repository.impl'
import type { PayoutRepository } from '@/features/payouts/domain/repositories/payout-repository'
import { ReviewRepositoryImpl } from '@/features/reviews/data/repositories/review.repository.impl'
import type { ReviewRepository } from '@/features/reviews/domain/repositories/review-repository'
import {
  AdvanceSellerFulfillmentUseCase,
  PlaceOrderUseCase,
  ProcessPaymentUseCase,
} from '@/features/orders/domain/use-cases/order.use-cases'
import {
  VendorApiDataSource,
  VendorRepositoryImpl,
} from '@/features/vendors/data/repositories/vendor.repository.impl'
import type { VendorRepository } from '@/features/vendors/domain/repositories/vendor-repository'
import {
  ApplyVendorStoreUseCase,
  ReviewVendorStoreUseCase,
} from '@/features/vendors/domain/use-cases/vendor.use-cases'

export interface AppDependencies {
  readonly tokenStorage: TokenStorage
  readonly httpClient: HttpClient
  readonly authRepository: AuthRepository
  readonly accountRecoveryRepository: AccountRecoveryRepository
  readonly addressRepository: AddressRepository
  readonly catalogRepository: CatalogRepository
  readonly vendorRepository: VendorRepository
  readonly inventoryRepository: InventoryRepository
  readonly cartRepository: CartRepository
  readonly orderRepository: OrderRepository
  readonly payoutRepository: PayoutRepository
  readonly auditRepository: AuditRepository
  readonly reviewRepository: ReviewRepository
  readonly notificationRepository: NotificationRepository
  readonly registerCustomerUseCase: RegisterCustomerUseCase
  readonly loginUseCase: LoginUseCase
  readonly logoutUseCase: LogoutUseCase
  readonly restoreSessionUseCase: RestoreSessionUseCase
  readonly searchCatalogUseCase: SearchCatalogUseCase
  readonly createSellerProductUseCase: CreateSellerProductUseCase
  readonly editSellerProductUseCase: EditSellerProductUseCase
  readonly updateSellerProductStatusUseCase: UpdateSellerProductStatusUseCase
  readonly createCategoryUseCase: CreateCategoryUseCase
  readonly applyVendorStoreUseCase: ApplyVendorStoreUseCase
  readonly reviewVendorStoreUseCase: ReviewVendorStoreUseCase
  readonly adjustSellerStockUseCase: AdjustSellerStockUseCase
  readonly loadCartUseCase: LoadCartUseCase
  readonly setCartItemQtyUseCase: SetCartItemQtyUseCase
  readonly mergeGuestCartOnAuthUseCase: MergeGuestCartOnAuthUseCase
  readonly placeOrderUseCase: PlaceOrderUseCase
  readonly processPaymentUseCase: ProcessPaymentUseCase
  readonly advanceSellerFulfillmentUseCase: AdvanceSellerFulfillmentUseCase
}

export function createAppDependencies(overrides?: Partial<AppDependencies>): AppDependencies {
  const tokenStorage = overrides?.tokenStorage ?? new BrowserTokenStorage()
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
  const httpClient = overrides?.httpClient ?? new HttpClient({ baseUrl, tokenStorage })

  const authRepository =
    overrides?.authRepository ?? new AuthRepositoryImpl(new AuthApiDataSource(httpClient), tokenStorage)
  const accountRecoveryRepository =
    overrides?.accountRecoveryRepository ?? new AccountRecoveryRepositoryImpl(httpClient)
  const addressRepository =
    overrides?.addressRepository ?? new AddressRepositoryImpl(httpClient)
  const catalogRepository =
    overrides?.catalogRepository ?? new CatalogRepositoryImpl(new CatalogApiDataSource(httpClient))
  const vendorRepository =
    overrides?.vendorRepository ?? new VendorRepositoryImpl(new VendorApiDataSource(httpClient))
  const inventoryRepository =
    overrides?.inventoryRepository ?? new InventoryRepositoryImpl(httpClient)
  const cartRepository = overrides?.cartRepository ?? new CartRepositoryImpl(httpClient)
  const orderRepository = overrides?.orderRepository ?? new OrderRepositoryImpl(httpClient)
  const payoutRepository = overrides?.payoutRepository ?? new PayoutRepositoryImpl(httpClient)
  const reviewRepository = overrides?.reviewRepository ?? new ReviewRepositoryImpl(httpClient)
  const notificationRepository =
    overrides?.notificationRepository ?? new NotificationRepositoryImpl(httpClient)

  return {
    tokenStorage,
    httpClient,
    authRepository,
    accountRecoveryRepository,
    addressRepository,
    catalogRepository,
    vendorRepository,
    inventoryRepository,
    cartRepository,
    orderRepository,
    payoutRepository,
    auditRepository: overrides?.auditRepository ?? new AuditRepositoryImpl(httpClient),
    reviewRepository,
    notificationRepository,
    registerCustomerUseCase:
      overrides?.registerCustomerUseCase ?? new RegisterCustomerUseCase(authRepository),
    loginUseCase: overrides?.loginUseCase ?? new LoginUseCase(authRepository),
    logoutUseCase: overrides?.logoutUseCase ?? new LogoutUseCase(authRepository),
    restoreSessionUseCase:
      overrides?.restoreSessionUseCase ?? new RestoreSessionUseCase(authRepository),
    searchCatalogUseCase:
      overrides?.searchCatalogUseCase ?? new SearchCatalogUseCase(catalogRepository),
    createSellerProductUseCase:
      overrides?.createSellerProductUseCase ?? new CreateSellerProductUseCase(catalogRepository),
    editSellerProductUseCase:
      overrides?.editSellerProductUseCase ?? new EditSellerProductUseCase(catalogRepository),
    updateSellerProductStatusUseCase:
      overrides?.updateSellerProductStatusUseCase ??
      new UpdateSellerProductStatusUseCase(catalogRepository),
    createCategoryUseCase:
      overrides?.createCategoryUseCase ?? new CreateCategoryUseCase(catalogRepository),
    applyVendorStoreUseCase:
      overrides?.applyVendorStoreUseCase ?? new ApplyVendorStoreUseCase(vendorRepository),
    reviewVendorStoreUseCase:
      overrides?.reviewVendorStoreUseCase ?? new ReviewVendorStoreUseCase(vendorRepository),
    adjustSellerStockUseCase:
      overrides?.adjustSellerStockUseCase ?? new AdjustSellerStockUseCase(inventoryRepository),
    loadCartUseCase: overrides?.loadCartUseCase ?? new LoadCartUseCase(cartRepository),
    setCartItemQtyUseCase:
      overrides?.setCartItemQtyUseCase ?? new SetCartItemQtyUseCase(cartRepository),
    mergeGuestCartOnAuthUseCase:
      overrides?.mergeGuestCartOnAuthUseCase ?? new MergeGuestCartOnAuthUseCase(cartRepository),
    placeOrderUseCase: overrides?.placeOrderUseCase ?? new PlaceOrderUseCase(orderRepository),
    processPaymentUseCase:
      overrides?.processPaymentUseCase ?? new ProcessPaymentUseCase(orderRepository),
    advanceSellerFulfillmentUseCase:
      overrides?.advanceSellerFulfillmentUseCase ??
      new AdvanceSellerFulfillmentUseCase(orderRepository),
  }
}

let activeContainer: AppDependencies | null = null

export function getContainer(): AppDependencies {
  if (!activeContainer) {
    activeContainer = createAppDependencies()
  }
  return activeContainer
}

export function setContainerForTests(container: AppDependencies): void {
  activeContainer = container
}
