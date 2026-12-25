/** One line of the admin history. */
export interface AuditEntry {
  readonly id: string
  readonly createdAt: string
  readonly actorEmail: string
  readonly action: string
  readonly targetLabel: string
  readonly amountSatang: number | null
  readonly note: string
}

export interface AuditPage {
  readonly items: readonly AuditEntry[]
  readonly totalCount: number
  readonly page: number
  readonly totalPages: number
}
