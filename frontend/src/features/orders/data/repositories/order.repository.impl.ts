import type { HttpClient } from '@/core/http/http-client'
import type {
  Coupon,
  CouponPreview,
  CreateCouponInput,
  DisputeStatus,
  DisputeTicket,
  ExpiredOrdersSweepResult,
  FulfillmentStatus,
  MockPaymentOutcome,
  OrderDetail,
  OrderItem,
  Page,
  PaymentProvider,
  PaymentTransaction,
  PlaceOrderInput,
  PlatformAdminAnalytics,
  SellerAnalytics,
  SellerSubOrder,
  ShippingAddress,
} from '../../domain/entities/order'
import type { OrderRepository } from '../../domain/repositories/order-repository'
import type {
  CouponPreviewResponseDto,
  CouponResponseDto,
  ExpiredOrdersSweepResponseDto,
  OrderDetailResponseDto,
  OrderItemResponseDto,
  PageResponseDto,
  PaymentConfigResponseDto,
  PaymentTransactionResponseDto,
  StartCheckoutResponseDto,
  PlatformAdminAnalyticsResponseDto,
  SellerAnalyticsResponseDto,
  SellerSubOrderResponseDto,
  ShippingAddressDto,
} from '../dto/order.dto'

export const OrderMapper = {
  toAddress(dto: ShippingAddressDto): ShippingAddress {
    return {
      recipientName: dto.recipient_name,
      phone: dto.phone,
      addressLine: dto.address_line,
      province: dto.province,
      postalCode: dto.postal_code,
    }
  },

  toItem(dto: OrderItemResponseDto): OrderItem {
    return {
      id: dto.id,
      skuId: dto.sku_id,
      productName: dto.product_name,
      skuCode: dto.sku_code,
      variantAttributes: { ...dto.variant_attributes },
      unitPriceSatang: dto.unit_price_satang,
      quantity: dto.quantity,
      lineTotalSatang: dto.line_total_satang,
    }
  },

  toSubOrder(dto: SellerSubOrderResponseDto): SellerSubOrder {
    return {
      id: dto.id,
      orderId: dto.order_id,
      orderNumber: dto.order_number,
      buyerUserId: dto.buyer_user_id,
      storeId: dto.store_id,
      storeName: dto.store_name,
      fulfillmentStatus: dto.fulfillment_status,
      subtotalSatang: dto.subtotal_satang,
      discountSatang: dto.discount_satang ?? 0,
      shippingFeeSatang: dto.shipping_fee_satang,
      paidSatang: dto.paid_satang,
      trackingNumber: dto.tracking_number,
      shippingAddress: OrderMapper.toAddress(dto.shipping_address),
      items: dto.items.map(OrderMapper.toItem),
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
      shipBy: dto.ship_by,
      deliveredAt: dto.delivered_at,
      returnWindowEndsAt: dto.return_window_ends_at,
      canBuyerCancel: dto.can_buyer_cancel,
      canBuyerConfirmReceipt: dto.can_buyer_confirm_receipt,
      canBuyerReportProblem: dto.can_buyer_report_problem,
    }
  },

  toOrderDetail(dto: OrderDetailResponseDto): OrderDetail {
    return {
      id: dto.id,
      orderNumber: dto.order_number,
      buyerUserId: dto.buyer_user_id,
      status: dto.status,
      totalSatang: dto.total_satang,
      couponCode: dto.coupon_code ?? '',
      discountSatang: dto.discount_satang ?? 0,
      shippingFeeSatang: dto.shipping_fee_satang,
      currency: dto.currency,
      shippingAddress: OrderMapper.toAddress(dto.shipping_address),
      idempotencyKey: dto.idempotency_key,
      reservationExpiresAt: dto.reservation_expires_at,
      subOrders: dto.sub_orders.map(OrderMapper.toSubOrder),
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
    }
  },

  toPage<TDto, T>(dto: PageResponseDto<TDto>, toItem: (item: TDto) => T): Page<T> {
    return {
      items: dto.items.map(toItem),
      totalCount: dto.total_count,
      page: dto.page,
      pageSize: dto.page_size,
      totalPages: dto.total_pages,
    }
  },

  toPayment(dto: PaymentTransactionResponseDto): PaymentTransaction {
    return {
      id: dto.id,
      orderId: dto.order_id,
      buyerUserId: dto.buyer_user_id,
      amountSatang: dto.amount_satang,
      currency: dto.currency,
      provider: dto.provider,
      providerReference: dto.provider_reference,
      idempotencyKey: dto.idempotency_key,
      status: dto.status,
      failureReason: dto.failure_reason,
      createdAt: dto.created_at,
      updatedAt: dto.updated_at,
    }
  },

  toSellerAnalytics(dto: SellerAnalyticsResponseDto): SellerAnalytics {
    return {
      grossPaidRevenueSatang: dto.gross_paid_revenue_satang,
      totalSubOrders: dto.total_sub_orders,
      awaitingFulfillmentCount: dto.awaiting_fulfillment_count,
      shippedCount: dto.shipped_count,
      deliveredCount: dto.delivered_count,
      cancelledOrRefundedCount: dto.cancelled_or_refunded_count,
      totalSkus: dto.total_skus,
      totalAvailableUnits: dto.total_available_units,
      totalReservedUnits: dto.total_reserved_units,
      lowStockSkusCount: dto.low_stock_skus_count,
      outOfStockSkusCount: dto.out_of_stock_skus_count,
    }
  },

  toAdminAnalytics(dto: PlatformAdminAnalyticsResponseDto): PlatformAdminAnalytics {
    return {
      paidGmvSatang: dto.paid_gmv_satang,
      totalOrdersCount: dto.total_orders_count,
      paidOrdersCount: dto.paid_orders_count,
      pendingPaymentOrdersCount: dto.pending_payment_orders_count,
      overdueUnpaidOrdersCount: dto.overdue_unpaid_orders_count,
      cancelledOrdersCount: dto.cancelled_orders_count,
      refundedOrdersCount: dto.refunded_orders_count,
      totalStores: dto.total_stores,
      pendingStoresCount: dto.pending_stores_count,
      approvedStoresCount: dto.approved_stores_count,
      suspendedStoresCount: dto.suspended_stores_count,
      activeProductsCount: dto.active_products_count,
      activeCategoriesCount: dto.active_categories_count,
    }
  },

  toSweepResult(dto: ExpiredOrdersSweepResponseDto): ExpiredOrdersSweepResult {
    return {
      expiredCount: dto.expired_count,
      expiredOrderNumbers: [...dto.expired_order_numbers],
    }
  },

  toCoupon(dto: CouponResponseDto): Coupon {
    return {
      id: dto.id,
      code: dto.code,
      discountType: dto.discount_type,
      discountValue: dto.discount_value,
      storeId: dto.store_id,
      minOrderSatang: dto.min_order_satang,
      maxUses: dto.max_uses,
      usedCount: dto.used_count,
      expiresAt: dto.expires_at,
      isActive: dto.is_active,
      createdAt: dto.created_at,
    }
  },
}

export class OrderRepositoryImpl implements OrderRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async placeOrder(input: PlaceOrderInput): Promise<OrderDetail> {
    const dto = await this.http.request<OrderDetailResponseDto>('/orders/checkout/', {
      method: 'POST',
      body: {
        recipient_name: input.recipientName,
        phone: input.phone,
        address_line: input.addressLine,
        province: input.province,
        postal_code: input.postalCode,
        idempotency_key: input.idempotencyKey,
        ...(input.couponCode ? { coupon_code: input.couponCode } : {}),
        expected_total_satang: input.expectedTotalSatang,
      },
    })
    return OrderMapper.toOrderDetail(dto)
  }

  async listBuyerOrders(page = 1): Promise<Page<OrderDetail>> {
    const dto = await this.http.request<PageResponseDto<OrderDetailResponseDto>>(
      `/orders/?page=${page}`,
    )
    return OrderMapper.toPage(dto, OrderMapper.toOrderDetail)
  }

  async getBuyerOrder(orderId: string): Promise<OrderDetail> {
    const dto = await this.http.request<OrderDetailResponseDto>(`/orders/${orderId}/`)
    return OrderMapper.toOrderDetail(dto)
  }

  async cancelUnpaidOrder(orderId: string): Promise<OrderDetail> {
    const dto = await this.http.request<OrderDetailResponseDto>(`/orders/${orderId}/cancel/`, {
      method: 'POST',
    })
    return OrderMapper.toOrderDetail(dto)
  }

  async cancelSubOrder(orderId: string, subOrderId: string): Promise<OrderDetail> {
    const dto = await this.http.request<OrderDetailResponseDto>(
      `/orders/${orderId}/sub-orders/${subOrderId}/cancel/`,
      { method: 'POST' },
    )
    return OrderMapper.toOrderDetail(dto)
  }

  async confirmReceipt(orderId: string, subOrderId: string): Promise<OrderDetail> {
    const dto = await this.http.request<OrderDetailResponseDto>(
      `/orders/${orderId}/sub-orders/${subOrderId}/confirm-receipt/`,
      { method: 'POST' },
    )
    return OrderMapper.toOrderDetail(dto)
  }

  async previewCoupon(couponCode: string): Promise<CouponPreview> {
    const dto = await this.http.request<CouponPreviewResponseDto>('/orders/coupons/preview/', {
      method: 'POST',
      body: { coupon_code: couponCode },
    })
    return {
      couponCode: dto.coupon_code,
      subtotalSatang: dto.subtotal_satang,
      discountSatang: dto.discount_satang,
      shippingFeeSatang: dto.shipping_fee_satang,
      finalTotalSatang: dto.final_total_satang,
    }
  }

  async listAdminCoupons(): Promise<readonly Coupon[]> {
    const dtos = await this.http.request<CouponResponseDto[]>('/orders/admin/coupons/')
    return dtos.map(OrderMapper.toCoupon)
  }

  async createAdminCoupon(input: CreateCouponInput): Promise<Coupon> {
    const dto = await this.http.request<CouponResponseDto>('/orders/admin/coupons/', {
      method: 'POST',
      body: {
        code: input.code,
        discount_type: input.discountType,
        discount_value: input.discountValue,
        min_order_satang: input.minOrderSatang ?? 0,
        max_uses: input.maxUses ?? 100,
      },
    })
    return OrderMapper.toCoupon(dto)
  }

  async listSellerSubOrders(page = 1): Promise<Page<SellerSubOrder>> {
    const dto = await this.http.request<PageResponseDto<SellerSubOrderResponseDto>>(
      `/orders/seller/sub-orders/?page=${page}`,
    )
    return OrderMapper.toPage(dto, OrderMapper.toSubOrder)
  }

  async advanceFulfillment(
    subOrderId: string,
    targetStatus: Extract<FulfillmentStatus, 'packed' | 'shipped' | 'delivered'>,
    trackingNumber = '',
  ): Promise<SellerSubOrder> {
    const dto = await this.http.request<SellerSubOrderResponseDto>(
      `/orders/seller/sub-orders/${subOrderId}/fulfillment/`,
      {
        method: 'POST',
        body: {
          target_status: targetStatus,
          tracking_number: trackingNumber,
        },
      },
    )
    return OrderMapper.toSubOrder(dto)
  }

  async processMockPayment(params: {
    orderId: string
    idempotencyKey: string
    simulateOutcome: MockPaymentOutcome
  }): Promise<PaymentTransaction> {
    const dto = await this.http.request<PaymentTransactionResponseDto>('/payments/checkout/', {
      method: 'POST',
      body: {
        order_id: params.orderId,
        idempotency_key: params.idempotencyKey,
        simulate_outcome: params.simulateOutcome,
      },
    })
    return OrderMapper.toPayment(dto)
  }

  async getPaymentProvider(): Promise<PaymentProvider> {
    const dto = await this.http.request<PaymentConfigResponseDto>('/payments/config/', {
      skipAuth: true,
    })
    return dto.provider
  }

  async startCheckout(orderId: string): Promise<string> {
    const dto = await this.http.request<StartCheckoutResponseDto>('/payments/checkout-sessions/', {
      method: 'POST',
      body: { order_id: orderId },
    })
    return dto.redirect_url
  }

  async confirmCheckout(checkoutId: string): Promise<void> {
    await this.http.request<void>('/payments/checkout-sessions/confirm/', {
      method: 'POST',
      body: { checkout_id: checkoutId },
    })
  }

  async listOrderPayments(orderId: string): Promise<readonly PaymentTransaction[]> {
    const dtos = await this.http.request<PaymentTransactionResponseDto[]>(
      `/payments/orders/${orderId}/`,
    )
    return dtos.map(OrderMapper.toPayment)
  }

  async refundOrderPayment(orderId: string): Promise<PaymentTransaction> {
    const dto = await this.http.request<PaymentTransactionResponseDto>(
      `/payments/orders/${orderId}/refund/`,
      { method: 'POST' },
    )
    return OrderMapper.toPayment(dto)
  }

  async getSellerAnalytics(): Promise<SellerAnalytics> {
    const dto = await this.http.request<SellerAnalyticsResponseDto>('/orders/seller/analytics/')
    return OrderMapper.toSellerAnalytics(dto)
  }

  async getPlatformAdminAnalytics(): Promise<PlatformAdminAnalytics> {
    const dto = await this.http.request<PlatformAdminAnalyticsResponseDto>(
      '/orders/admin/analytics/',
    )
    return OrderMapper.toAdminAnalytics(dto)
  }

  async sweepExpiredOrders(): Promise<ExpiredOrdersSweepResult> {
    const dto = await this.http.request<ExpiredOrdersSweepResponseDto>(
      '/orders/admin/expire-overdue/',
      { method: 'POST' },
    )
    return OrderMapper.toSweepResult(dto)
  }

  private mapDispute(d: {
    id: string
    sub_order_id: string
    order_id: string
    order_number: string
    buyer_user_id: string
    store_id: string
    store_name: string
    status: DisputeStatus
    reason: string
    evidence_url: string
    seller_response: string
    admin_notes: string
    refund_amount_satang: number
    resolved_at: string | null
    created_at: string
  }): DisputeTicket {
    return {
      id: d.id,
      subOrderId: d.sub_order_id,
      orderId: d.order_id,
      orderNumber: d.order_number,
      buyerUserId: d.buyer_user_id,
      storeId: d.store_id,
      storeName: d.store_name,
      status: d.status,
      reason: d.reason,
      evidenceUrl: d.evidence_url,
      sellerResponse: d.seller_response,
      adminNotes: d.admin_notes,
      refundAmountSatang: d.refund_amount_satang,
      resolvedAt: d.resolved_at,
      createdAt: d.created_at,
    }
  }

  async openDispute(input: {
    orderId: string
    subOrderId: string
    reason: string
    evidenceUrl?: string
  }): Promise<DisputeTicket> {
    const dto = await this.http.request<Parameters<OrderRepositoryImpl['mapDispute']>[0]>(
      `/orders/${input.orderId}/sub-orders/${input.subOrderId}/dispute/`,
      {
        method: 'POST',
        body: {
          reason: input.reason,
          evidence_url: input.evidenceUrl ?? '',
        },
      },
    )
    return this.mapDispute(dto)
  }

  async listBuyerDisputes(): Promise<readonly DisputeTicket[]> {
    const dtos = await this.http.request<Array<Parameters<OrderRepositoryImpl['mapDispute']>[0]>>(
      '/orders/disputes/',
    )
    return dtos.map((d) => this.mapDispute(d))
  }

  async listSellerDisputes(): Promise<readonly DisputeTicket[]> {
    const dtos = await this.http.request<Array<Parameters<OrderRepositoryImpl['mapDispute']>[0]>>(
      '/orders/seller/disputes/',
    )
    return dtos.map((d) => this.mapDispute(d))
  }

  async sellerRespondDispute(disputeId: string, sellerResponse: string): Promise<DisputeTicket> {
    const dto = await this.http.request<Parameters<OrderRepositoryImpl['mapDispute']>[0]>(
      `/orders/seller/disputes/${disputeId}/respond/`,
      {
        method: 'POST',
        body: { seller_response: sellerResponse },
      },
    )
    return this.mapDispute(dto)
  }

  async listAdminDisputes(statusFilter = ''): Promise<readonly DisputeTicket[]> {
    const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ''
    const dtos = await this.http.request<Array<Parameters<OrderRepositoryImpl['mapDispute']>[0]>>(
      `/orders/admin/disputes/${qs}`,
    )
    return dtos.map((d) => this.mapDispute(d))
  }

  async adminResolveDispute(
    disputeId: string,
    decision: 'approve_refund' | 'reject',
    adminNotes = '',
  ): Promise<DisputeTicket> {
    const dto = await this.http.request<Parameters<OrderRepositoryImpl['mapDispute']>[0]>(
      `/orders/admin/disputes/${disputeId}/resolve/`,
      {
        method: 'POST',
        body: { decision, admin_notes: adminNotes },
      },
    )
    return this.mapDispute(dto)
  }
}
