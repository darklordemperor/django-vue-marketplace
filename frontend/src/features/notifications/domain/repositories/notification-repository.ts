import type { NotificationFeed } from '../entities/notification'

export interface NotificationRepository {
  getFeed(): Promise<NotificationFeed>
  markRead(notificationId: string): Promise<void>
  markAllRead(): Promise<number>
}
