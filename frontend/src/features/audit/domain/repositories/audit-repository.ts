import type { AuditPage } from '../entities/audit'

export interface AuditRepository {
  listEntries(page?: number): Promise<AuditPage>
}
