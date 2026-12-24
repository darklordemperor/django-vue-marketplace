import type { PayoutRequest, SellerWalletSummary } from '../entities/payout'

export interface PayoutRepository {
  getSellerWallet(): Promise<SellerWalletSummary>
  createPayoutRequest(input: {
    amountSatang: number
    bankAccountLabel: string
  }): Promise<PayoutRequest>
  listAdminPayoutRequests(): Promise<readonly PayoutRequest[]>
  reviewPayoutRequest(
    payoutId: string,
    action: 'approve' | 'reject',
    adminNotes?: string,
  ): Promise<PayoutRequest>
}
