import type { HttpClient } from '@/core/http/http-client'
import type { StockItem, StockMovement } from '../../domain/entities/inventory'
import type { InventoryRepository } from '../../domain/repositories/inventory-repository'
import type { StockItemResponseDto, StockMovementResponseDto } from '../dto/inventory.dto'

export const InventoryMapper = {
  toStockItem(dto: StockItemResponseDto): StockItem {
    return {
      id: dto.id,
      skuId: dto.sku_id,
      storeId: dto.store_id,
      skuCode: dto.sku_code,
      productName: dto.product_name,
      availableQty: dto.available_qty,
      reservedQty: dto.reserved_qty,
      updatedAt: dto.updated_at,
    }
  },

  toMovement(dto: StockMovementResponseDto): StockMovement {
    return {
      id: dto.id,
      stockItemId: dto.stock_item_id,
      skuId: dto.sku_id,
      storeId: dto.store_id,
      movementType: dto.movement_type,
      deltaQty: dto.delta_qty,
      balanceAfter: dto.balance_after,
      reason: dto.reason,
      actorUserId: dto.actor_user_id,
      createdAt: dto.created_at,
    }
  },
}

export class InventoryRepositoryImpl implements InventoryRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async listSellerStockItems(): Promise<readonly StockItem[]> {
    const dtos = await this.http.request<StockItemResponseDto[]>('/inventory/seller/items/')
    return dtos.map(InventoryMapper.toStockItem)
  }

  async adjustSellerStock(skuId: string, deltaQty: number, reason: string): Promise<StockItem> {
    const dto = await this.http.request<StockItemResponseDto>(
      `/inventory/seller/skus/${skuId}/adjust/`,
      {
        method: 'POST',
        body: { delta_qty: deltaQty, reason },
      },
    )
    return InventoryMapper.toStockItem(dto)
  }

  async listSkuMovements(skuId: string): Promise<readonly StockMovement[]> {
    const dtos = await this.http.request<StockMovementResponseDto[]>(
      `/inventory/seller/skus/${skuId}/movements/`,
    )
    return dtos.map(InventoryMapper.toMovement)
  }
}
