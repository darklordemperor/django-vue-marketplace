import type {
  Coupon,
  CouponPreview,
  CreateCouponInput,
  DisputeTicket,
  ExpiredOrdersSweepResult,
  FulfillmentStatus,
  MockPaymentOutcome,
  OrderDetail,
  Page,
  PaymentProvider,
  PaymentTransaction,
  PlaceOrderInput,
  PlatformAdminAnalytics,
  SellerAnalytics,
  SellerSubOrder,
} from '../entities/order'

export interface OrderRepository {
  placeOrder(input: PlaceOrderInput): Promise<OrderDetail>
  listBuyerOrders(page?: number): Promise<Page<OrderDetail>>
  getBuyerOrder(orderId: string): Promise<OrderDetail>
  cancelUnpaidOrder(orderId: string): Promise<OrderDetail>
  cancelSubOrder(orderId: string, subOrderId: string): Promise<OrderDetail>
  /** The buyer has the parcel; the seller can now withdraw its money. */
  confirmReceipt(orderId: string, subOrderId: string): Promise<OrderDetail>
  previewCoupon(couponCode: string): Promise<CouponPreview>
  listAdminCoupons(): Promise<readonly Coupon[]>
  createAdminCoupon(input: CreateCouponInput): Promise<Coupon>
  listSellerSubOrders(page?: number): Promise<Page<SellerSubOrder>>
  advanceFulfillment(
    subOrderId: string,
    targetStatus: Extract<FulfillmentStatus, 'packed' | 'shipped' | 'delivered'>,
    trackingNumber?: string,
  ): Promise<SellerSubOrder>
  processMockPayment(params: {
    orderId: string
    idempotencyKey: string
    simulateOutcome: MockPaymentOutcome
  }): Promise<PaymentTransaction>
  getPaymentProvider(): Promise<PaymentProvider>
  /** Returns the address of the provider's payment page. */
  startCheckout(orderId: string): Promise<string>
  /** Asks the provider whether a checkout was paid, then updates the order. */
  confirmCheckout(checkoutId: string): Promise<void>
  listOrderPayments(orderId: string): Promise<readonly PaymentTransaction[]>
  refundOrderPayment(orderId: string): Promise<PaymentTransaction>
  getSellerAnalytics(): Promise<SellerAnalytics>
  getPlatformAdminAnalytics(): Promise<PlatformAdminAnalytics>
  sweepExpiredOrders(): Promise<ExpiredOrdersSweepResult>
  openDispute(input: {
    orderId: string
    subOrderId: string
    reason: string
    evidenceUrl?: string
  }): Promise<DisputeTicket>
  listBuyerDisputes(): Promise<readonly DisputeTicket[]>
  listSellerDisputes(): Promise<readonly DisputeTicket[]>
  sellerRespondDispute(disputeId: string, sellerResponse: string): Promise<DisputeTicket>
  listAdminDisputes(statusFilter?: string): Promise<readonly DisputeTicket[]>
  adminResolveDispute(
    disputeId: string,
    decision: 'approve_refund' | 'reject',
    adminNotes?: string,
  ): Promise<DisputeTicket>
}
