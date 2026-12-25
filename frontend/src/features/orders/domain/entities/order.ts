export type OrderStatus = 'pending_payment' | 'paid' | 'cancelled' | 'refunded'
export type FulfillmentStatus =
  | 'awaiting_payment'
  | 'processing'
  | 'packed'
  | 'shipped'
  | 'delivered'
  | 'cancelled'
  | 'refunded'
export type PaymentStatus = 'succeeded' | 'failed' | 'refunded'
export type MockPaymentOutcome = 'succeed' | 'fail'
export type CouponDiscountType = 'percentage' | 'fixed_satang'

export interface Coupon {
  readonly id: string
  readonly code: string
  readonly discountType: CouponDiscountType
  readonly discountValue: number
  readonly storeId: string | null
  readonly minOrderSatang: number
  readonly maxUses: number
  readonly usedCount: number
  readonly expiresAt: string | null
  readonly isActive: boolean
  readonly createdAt: string
}

export interface CouponPreview {
  readonly couponCode: string
  readonly subtotalSatang: number
  readonly discountSatang: number
  readonly shippingFeeSatang: number
  readonly finalTotalSatang: number
}

export interface CreateCouponInput {
  readonly code: string
  readonly discountType: CouponDiscountType
  readonly discountValue: number
  readonly minOrderSatang?: number
  readonly maxUses?: number
}

export interface ShippingAddress {
  readonly recipientName: string
  readonly phone: string
  readonly addressLine: string
  readonly province: string
  readonly postalCode: string
}

export interface OrderItem {
  readonly id: string
  readonly skuId: string
  readonly productName: string
  readonly skuCode: string
  readonly variantAttributes: Readonly<Record<string, string>>
  readonly unitPriceSatang: number
  readonly quantity: number
  readonly lineTotalSatang: number
}

export interface SellerSubOrder {
  readonly id: string
  readonly orderId: string
  readonly orderNumber: string
  readonly buyerUserId: string
  readonly storeId: string
  readonly storeName: string
  readonly fulfillmentStatus: FulfillmentStatus
  readonly subtotalSatang: number
  readonly discountSatang: number
  readonly shippingFeeSatang: number
  /** Products after the discount, plus the shipping fee. */
  readonly paidSatang: number
  readonly trackingNumber: string
  readonly shippingAddress: ShippingAddress
  readonly items: readonly OrderItem[]
  readonly createdAt: string
  readonly updatedAt: string
  readonly shipBy: string
  readonly deliveredAt: string | null
  readonly returnWindowEndsAt: string | null
  readonly canBuyerCancel: boolean
  readonly canBuyerConfirmReceipt: boolean
  readonly canBuyerReportProblem: boolean
}

export interface OrderDetail {
  readonly id: string
  readonly orderNumber: string
  readonly buyerUserId: string
  readonly status: OrderStatus
  readonly totalSatang: number
  readonly couponCode: string
  readonly discountSatang: number
  readonly shippingFeeSatang: number
  readonly currency: string
  readonly shippingAddress: ShippingAddress
  readonly idempotencyKey: string
  readonly reservationExpiresAt: string
  readonly subOrders: readonly SellerSubOrder[]
  readonly createdAt: string
  readonly updatedAt: string
}

export interface Page<T> {
  readonly items: readonly T[]
  readonly totalCount: number
  readonly page: number
  readonly pageSize: number
  readonly totalPages: number
}

export interface PlaceOrderInput {
  readonly recipientName: string
  readonly phone: string
  readonly addressLine: string
  readonly province: string
  readonly postalCode: string
  readonly idempotencyKey: string
  readonly couponCode?: string
  /** The total on screen. The server refuses the order when it became different. */
  readonly expectedTotalSatang: number
}

export type PaymentProvider = 'mock_gateway' | 'stripe'

export interface PaymentTransaction {
  readonly id: string
  readonly orderId: string
  readonly buyerUserId: string
  readonly amountSatang: number
  readonly currency: string
  readonly provider: string
  readonly providerReference: string
  readonly idempotencyKey: string
  readonly status: PaymentStatus
  readonly failureReason: string
  readonly createdAt: string
  readonly updatedAt: string
}

export interface ExpiredOrdersSweepResult {
  readonly expiredCount: number
  readonly expiredOrderNumbers: readonly string[]
}

export interface SellerAnalytics {
  readonly grossPaidRevenueSatang: number
  readonly totalSubOrders: number
  readonly awaitingFulfillmentCount: number
  readonly shippedCount: number
  readonly deliveredCount: number
  readonly cancelledOrRefundedCount: number
  readonly totalSkus: number
  readonly totalAvailableUnits: number
  readonly totalReservedUnits: number
  readonly lowStockSkusCount: number
  readonly outOfStockSkusCount: number
}

export interface PlatformAdminAnalytics {
  readonly paidGmvSatang: number
  readonly totalOrdersCount: number
  readonly paidOrdersCount: number
  readonly pendingPaymentOrdersCount: number
  readonly overdueUnpaidOrdersCount: number
  readonly cancelledOrdersCount: number
  readonly refundedOrdersCount: number
  readonly totalStores: number
  readonly pendingStoresCount: number
  readonly approvedStoresCount: number
  readonly suspendedStoresCount: number
  readonly activeProductsCount: number
  readonly activeCategoriesCount: number
}

export type DisputeStatus = 'open' | 'seller_responded' | 'approved_refund' | 'rejected'

export interface DisputeTicket {
  readonly id: string
  readonly subOrderId: string
  readonly orderId: string
  readonly orderNumber: string
  readonly buyerUserId: string
  readonly storeId: string
  readonly storeName: string
  readonly status: DisputeStatus
  readonly reason: string
  readonly evidenceUrl: string
  readonly sellerResponse: string
  readonly adminNotes: string
  readonly refundAmountSatang: number
  readonly resolvedAt: string | null
  readonly createdAt: string
}
