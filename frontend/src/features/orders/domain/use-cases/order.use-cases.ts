import type {
  FulfillmentStatus,
  MockPaymentOutcome,
  OrderDetail,
  PaymentTransaction,
  PlaceOrderInput,
  SellerSubOrder,
} from '../entities/order'
import type { OrderRepository } from '../repositories/order-repository'

export class PlaceOrderUseCase {
  private readonly repo: OrderRepository

  constructor(repo: OrderRepository) {
    this.repo = repo
  }

  execute(input: PlaceOrderInput): Promise<OrderDetail> {
    return this.repo.placeOrder({
      recipientName: input.recipientName.trim(),
      phone: input.phone.trim(),
      addressLine: input.addressLine.trim(),
      province: input.province.trim(),
      postalCode: input.postalCode.trim(),
      idempotencyKey: input.idempotencyKey.trim(),
      couponCode: input.couponCode?.trim().toUpperCase() || undefined,
      expectedTotalSatang: input.expectedTotalSatang,
    })
  }
}

export class ProcessPaymentUseCase {
  private readonly repo: OrderRepository

  constructor(repo: OrderRepository) {
    this.repo = repo
  }

  execute(params: {
    orderId: string
    idempotencyKey: string
    simulateOutcome: MockPaymentOutcome
  }): Promise<PaymentTransaction> {
    return this.repo.processMockPayment(params)
  }
}

export class AdvanceSellerFulfillmentUseCase {
  private readonly repo: OrderRepository

  constructor(repo: OrderRepository) {
    this.repo = repo
  }

  execute(
    subOrderId: string,
    targetStatus: Extract<FulfillmentStatus, 'packed' | 'shipped' | 'delivered'>,
    trackingNumber = '',
  ): Promise<SellerSubOrder> {
    return this.repo.advanceFulfillment(subOrderId, targetStatus, trackingNumber.trim())
  }
}
