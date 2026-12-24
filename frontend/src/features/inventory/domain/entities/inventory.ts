export type StockMovementType =
  | 'initial'
  | 'restock'
  | 'adjustment'
  | 'reserve'
  | 'release'
  | 'deduct'

export interface StockItem {
  readonly id: string
  readonly skuId: string
  readonly storeId: string
  readonly skuCode: string
  readonly productName: string
  readonly availableQty: number
  readonly reservedQty: number
  readonly updatedAt: string
}

export interface StockMovement {
  readonly id: string
  readonly stockItemId: string
  readonly skuId: string
  readonly storeId: string
  readonly movementType: StockMovementType
  readonly deltaQty: number
  readonly balanceAfter: number
  readonly reason: string
  readonly actorUserId: string
  readonly createdAt: string
}
