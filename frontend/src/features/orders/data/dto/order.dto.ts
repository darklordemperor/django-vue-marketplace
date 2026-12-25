import type {
  CouponDiscountType,
  FulfillmentStatus,
  OrderStatus,
  PaymentStatus,
} from '../../domain/entities/order'

export interface CouponResponseDto {
  id: string
  code: string
  discount_type: CouponDiscountType
  discount_value: number
  store_id: string | null
  min_order_satang: number
  max_uses: number
  used_count: number
  expires_at: string | null
  is_active: boolean
  created_at: string
}

export interface CouponPreviewResponseDto {
  coupon_code: string
  subtotal_satang: number
  discount_satang: number
  shipping_fee_satang: number
  final_total_satang: number
}

export interface ShippingAddressDto {
  recipient_name: string
  phone: string
  address_line: string
  province: string
  postal_code: string
}

export interface OrderItemResponseDto {
  id: string
  sku_id: string
  product_name: string
  sku_code: string
  variant_attributes: Record<string, string>
  unit_price_satang: number
  quantity: number
  line_total_satang: number
}

export interface SellerSubOrderResponseDto {
  id: string
  order_id: string
  order_number: string
  buyer_user_id: string
  store_id: string
  store_name: string
  fulfillment_status: FulfillmentStatus
  subtotal_satang: number
  discount_satang?: number
  shipping_fee_satang: number
  paid_satang: number
  tracking_number: string
  shipping_address: ShippingAddressDto
  items: OrderItemResponseDto[]
  created_at: string
  updated_at: string
  ship_by: string
  delivered_at: string | null
  return_window_ends_at: string | null
  can_buyer_cancel: boolean
  can_buyer_confirm_receipt: boolean
  can_buyer_report_problem: boolean
}

export interface OrderDetailResponseDto {
  id: string
  order_number: string
  buyer_user_id: string
  status: OrderStatus
  total_satang: number
  coupon_code?: string
  discount_satang?: number
  shipping_fee_satang: number
  currency: string
  shipping_address: ShippingAddressDto
  idempotency_key: string
  reservation_expires_at: string
  sub_orders: SellerSubOrderResponseDto[]
  created_at: string
  updated_at: string
}

export interface PageResponseDto<TDto> {
  items: TDto[]
  total_count: number
  page: number
  page_size: number
  total_pages: number
}

export interface PaymentConfigResponseDto {
  provider: 'mock_gateway' | 'stripe'
}

export interface StartCheckoutResponseDto {
  redirect_url: string
}

export interface PaymentTransactionResponseDto {
  id: string
  order_id: string
  buyer_user_id: string
  amount_satang: number
  currency: string
  provider: string
  provider_reference: string
  idempotency_key: string
  status: PaymentStatus
  failure_reason: string
  created_at: string
  updated_at: string
}

export interface ExpiredOrdersSweepResponseDto {
  expired_count: number
  expired_order_numbers: string[]
}

export interface SellerAnalyticsResponseDto {
  gross_paid_revenue_satang: number
  total_sub_orders: number
  awaiting_fulfillment_count: number
  shipped_count: number
  delivered_count: number
  cancelled_or_refunded_count: number
  total_skus: number
  total_available_units: number
  total_reserved_units: number
  low_stock_skus_count: number
  out_of_stock_skus_count: number
}

export interface PlatformAdminAnalyticsResponseDto {
  paid_gmv_satang: number
  total_orders_count: number
  paid_orders_count: number
  pending_payment_orders_count: number
  overdue_unpaid_orders_count: number
  cancelled_orders_count: number
  refunded_orders_count: number
  total_stores: number
  pending_stores_count: number
  approved_stores_count: number
  suspended_stores_count: number
  active_products_count: number
  active_categories_count: number
}
