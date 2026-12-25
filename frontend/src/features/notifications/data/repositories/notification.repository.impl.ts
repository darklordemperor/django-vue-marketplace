import type { HttpClient } from '@/core/http/http-client'
import type { NotificationFeed, NotificationItem } from '../../domain/entities/notification'
import type { NotificationRepository } from '../../domain/repositories/notification-repository'

interface NotificationDto {
  id: string
  category: string
  title: string
  body: string
  action_url: string
  is_read: boolean
  created_at: string
}

interface NotificationFeedDto {
  unread_count: number
  items: NotificationDto[]
}

function toItem(dto: NotificationDto): NotificationItem {
  return {
    id: dto.id,
    category: dto.category,
    title: dto.title,
    body: dto.body,
    actionUrl: dto.action_url,
    isRead: dto.is_read,
    createdAt: dto.created_at,
  }
}

export class NotificationRepositoryImpl implements NotificationRepository {
  private readonly http: HttpClient

  constructor(http: HttpClient) {
    this.http = http
  }

  async getFeed(): Promise<NotificationFeed> {
    const dto = await this.http.request<NotificationFeedDto>('/notifications/')
    return {
      unreadCount: dto.unread_count,
      items: dto.items.map(toItem),
    }
  }

  async markRead(notificationId: string): Promise<void> {
    await this.http.request<void>(`/notifications/${notificationId}/read/`, { method: 'POST' })
  }

  async markAllRead(): Promise<number> {
    const dto = await this.http.request<{ marked_count: number }>('/notifications/read-all/', {
      method: 'POST',
    })
    return dto.marked_count
  }

  waitForNews(onNews: () => void, signal: AbortSignal): Promise<boolean> {
    return this.http.listen('/notifications/stream/', onNews, signal)
  }
}
