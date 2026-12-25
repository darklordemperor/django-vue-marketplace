export interface CartItemResponseDto {
  sku_id: string
  product_id: string
  store_id: string
  store_name: string
  product_name: string
  product_slug: string
  sku_code: string
  attributes: Record<string, string>
  unit_price_satang: number
  quantity: number
  available_qty: number
  line_total_satang: number
  is_stock_sufficient: boolean
}

export interface CartVendorGroupResponseDto {
  store_id: string
  store_name: string
  subtotal_satang: number
  shipping_fee_satang: number
  items: CartItemResponseDto[]
}

export interface CartViewResponseDto {
  total_items: number
  subtotal_satang: number
  shipping_fee_satang: number
  total_satang: number
  vendor_groups: CartVendorGroupResponseDto[]
  items: CartItemResponseDto[]
}
