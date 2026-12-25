import type { components } from '@/core/api/openapi.generated'
import type { HttpClient } from '@/core/http/http-client'
import type { AuditPage } from '../../domain/entities/audit'
import type { AuditRepository } from '../../domain/repositories/audit-repository'

type PageDto = components['schemas']['PagedAuditEntryResponse']

export class AuditRepositoryImpl implements AuditRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async listEntries(page = 1): Promise<AuditPage> {
    const dto = await this.http.request<PageDto>(`/audit/admin/entries/?page=${page}`)
    return {
      items: dto.items.map((entry) => ({
        id: entry.id,
        createdAt: entry.created_at,
        actorEmail: entry.actor_email,
        action: entry.action,
        targetLabel: entry.target_label,
        amountSatang: entry.amount_satang,
        note: entry.note,
      })),
      totalCount: dto.total_count,
      page: dto.page,
      totalPages: dto.total_pages,
    }
  }
}
