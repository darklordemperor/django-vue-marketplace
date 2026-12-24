import type { StockMovementType } from '../../domain/entities/inventory'

export interface StockItemResponseDto {
  id: string
  sku_id: string
  store_id: string
  sku_code: string
  product_name: string
  available_qty: number
  reserved_qty: number
  updated_at: string
}

export interface StockMovementResponseDto {
  id: string
  stock_item_id: string
  sku_id: string
  store_id: string
  movement_type: StockMovementType
  delta_qty: number
  balance_after: number
  reason: string
  actor_user_id: string
  created_at: string
}
