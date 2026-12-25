import type { HttpClient } from '@/core/http/http-client'
import type {
  LedgerEntryType,
  PayoutLedgerEntry,
  PayoutRequest,
  PayoutRequestStatus,
  SellerWalletSummary,
} from '../../domain/entities/payout'
import type { PayoutRepository } from '../../domain/repositories/payout-repository'

interface LedgerEntryDto {
  id: string
  sub_order_id: string | null
  entry_type: LedgerEntryType
  signed_amount_satang: number
  description: string
  created_at: string
}

interface PayoutRequestDto {
  id: string
  store_id: string
  store_name: string
  amount_satang: number
  status: PayoutRequestStatus
  bank_account_label: string
  admin_notes: string
  created_at: string
  updated_at: string
}

interface SellerWalletDto {
  store_id: string
  gross_earned_satang: number
  platform_fees_satang: number
  clawbacks_satang: number
  paid_out_satang: number
  pending_payout_satang: number
  held_satang: number
  available_balance_satang: number
  entries: LedgerEntryDto[]
  requests: PayoutRequestDto[]
}

function mapEntry(d: LedgerEntryDto): PayoutLedgerEntry {
  return {
    id: d.id,
    subOrderId: d.sub_order_id,
    entryType: d.entry_type,
    signedAmountSatang: d.signed_amount_satang,
    description: d.description,
    createdAt: d.created_at,
  }
}

function mapRequest(d: PayoutRequestDto): PayoutRequest {
  return {
    id: d.id,
    storeId: d.store_id,
    storeName: d.store_name,
    amountSatang: d.amount_satang,
    status: d.status,
    bankAccountLabel: d.bank_account_label,
    adminNotes: d.admin_notes,
    createdAt: d.created_at,
    updatedAt: d.updated_at,
  }
}

export class PayoutRepositoryImpl implements PayoutRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async getSellerWallet(): Promise<SellerWalletSummary> {
    const d = await this.http.request<SellerWalletDto>('/payouts/seller/wallet/')
    return {
      storeId: d.store_id,
      grossEarnedSatang: d.gross_earned_satang,
      platformFeesSatang: d.platform_fees_satang,
      clawbacksSatang: d.clawbacks_satang,
      paidOutSatang: d.paid_out_satang,
      pendingPayoutSatang: d.pending_payout_satang,
      heldSatang: d.held_satang,
      availableBalanceSatang: d.available_balance_satang,
      entries: d.entries.map(mapEntry),
      requests: d.requests.map(mapRequest),
    }
  }

  async createPayoutRequest(input: {
    amountSatang: number
    bankAccountLabel: string
  }): Promise<PayoutRequest> {
    const d = await this.http.request<PayoutRequestDto>('/payouts/seller/requests/', {
      method: 'POST',
      body: {
        amount_satang: input.amountSatang,
        bank_account_label: input.bankAccountLabel,
      },
    })
    return mapRequest(d)
  }

  async listAdminPayoutRequests(): Promise<readonly PayoutRequest[]> {
    const dtos = await this.http.request<PayoutRequestDto[]>('/payouts/admin/requests/')
    return dtos.map(mapRequest)
  }

  async reviewPayoutRequest(
    payoutId: string,
    action: 'approve' | 'reject',
    adminNotes = '',
  ): Promise<PayoutRequest> {
    const d = await this.http.request<PayoutRequestDto>(
      `/payouts/admin/requests/${payoutId}/review/`,
      {
        method: 'POST',
        body: { action, admin_notes: adminNotes },
      },
    )
    return mapRequest(d)
  }
}
