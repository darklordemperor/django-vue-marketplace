import type { StockItem, StockMovement } from '../entities/inventory'

export interface InventoryRepository {
  listSellerStockItems(): Promise<readonly StockItem[]>
  adjustSellerStock(skuId: string, deltaQty: number, reason: string): Promise<StockItem>
  listSkuMovements(skuId: string): Promise<readonly StockMovement[]>
}
