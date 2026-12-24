export interface NotificationItem {
  readonly id: string
  readonly category: string
  readonly title: string
  readonly body: string
  readonly actionUrl: string
  readonly isRead: boolean
  readonly createdAt: string
}

export interface NotificationFeed {
  readonly unreadCount: number
  readonly items: readonly NotificationItem[]
}
