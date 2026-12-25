import type { NotificationFeed } from '../entities/notification'

export interface NotificationRepository {
  getFeed(): Promise<NotificationFeed>
  markRead(notificationId: string): Promise<void>
  markAllRead(): Promise<number>
  /**
   * Calls `onNews` once when connected and on every new notification.
   * Ends when the server or `signal` stops it. False when the server can't push.
   */
  waitForNews(onNews: () => void, signal: AbortSignal): Promise<boolean>
}
