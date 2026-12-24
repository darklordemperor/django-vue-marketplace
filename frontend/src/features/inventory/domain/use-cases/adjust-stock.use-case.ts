import type { StockItem } from '../entities/inventory'
import type { InventoryRepository } from '../repositories/inventory-repository'

export class AdjustSellerStockUseCase {
  private readonly repo: InventoryRepository

  constructor(repo: InventoryRepository) {
    this.repo = repo
  }

  execute(skuId: string, deltaQty: number, reason: string): Promise<StockItem> {
    return this.repo.adjustSellerStock(skuId, deltaQty, reason.trim())
  }
}
