export type LedgerEntryType =
  | 'sale_credit'
  | 'platform_fee'
  | 'payout_debit'
  | 'refund_clawback'
export type PayoutRequestStatus = 'pending' | 'approved' | 'paid' | 'rejected'

export interface PayoutLedgerEntry {
  readonly id: string
  readonly subOrderId: string | null
  readonly entryType: LedgerEntryType
  readonly signedAmountSatang: number
  readonly description: string
  readonly createdAt: string
}

export interface PayoutRequest {
  readonly id: string
  readonly storeId: string
  readonly storeName: string
  readonly amountSatang: number
  readonly status: PayoutRequestStatus
  readonly bankAccountLabel: string
  readonly adminNotes: string
  readonly createdAt: string
  readonly updatedAt: string
}

export interface SellerWalletSummary {
  readonly storeId: string
  readonly grossEarnedSatang: number
  readonly platformFeesSatang: number
  readonly clawbacksSatang: number
  readonly paidOutSatang: number
  readonly pendingPayoutSatang: number
  /** From delivered sales the buyer can still report a problem with. */
  readonly heldSatang: number
  readonly availableBalanceSatang: number
  readonly entries: readonly PayoutLedgerEntry[]
  readonly requests: readonly PayoutRequest[]
}
