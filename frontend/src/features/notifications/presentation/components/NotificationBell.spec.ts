import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createAppDependencies, setContainerForTests } from '@/core/di/container'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { NotificationItem } from '../../domain/entities/notification'
import type { NotificationRepository } from '../../domain/repositories/notification-repository'
import NotificationBell from './NotificationBell.vue'

vi.mock('vue-router', () => ({ useRouter: () => ({ push: vi.fn() }) }))

function item(id: number): NotificationItem {
  return {
    id: `n-${id}`,
    category: 'order',
    title: `News ${id}`,
    body: 'Body',
    actionUrl: '/orders/1',
    isRead: false,
    createdAt: `2026-12-25T00:00:0${id}Z`,
  }
}

const getFeed = vi.fn<NotificationRepository['getFeed']>()
const waitForNews = vi.fn<NotificationRepository['waitForNews']>()

function serverHas(...items: NotificationItem[]) {
  getFeed.mockResolvedValue({ unreadCount: items.length, items })
}

async function open() {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  auth.$patch({ currentUser: { id: 'u-1', fullName: 'Buyer', role: 'customer' } } as never)
  const wrapper = mount(NotificationBell)
  await flushPromises()
  return wrapper
}

describe('NotificationBell', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    getFeed.mockReset()
    waitForNews.mockReset()
    setContainerForTests(
      createAppDependencies({
        notificationRepository: { getFeed, waitForNews } as unknown as NotificationRepository,
      }),
    )
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('shows news that the server pushes, but not what was there before', async () => {
    let push = () => {}
    waitForNews.mockImplementation((onNews) => {
      push = onNews
      return new Promise(() => {})
    })
    serverHas(item(1))
    const wrapper = await open()
    expect(wrapper.get('[data-testid=notification-unread-badge]').text()).toBe('1')
    expect(wrapper.get('[role=status]').text()).toBe('')

    serverHas(item(2), item(1))
    push()
    await flushPromises()
    expect(wrapper.get('[data-testid=notification-unread-badge]').text()).toBe('2')
    expect(wrapper.get('[role=status]').text()).toContain('News 2')

    await vi.advanceTimersByTimeAsync(8_000)
    expect(wrapper.get('[role=status]').text()).toBe('')
    wrapper.unmount()
  })

  it('asks every half minute when the server cannot push', async () => {
    waitForNews.mockResolvedValue(false)
    serverHas()
    const wrapper = await open()
    serverHas(item(1))
    await vi.advanceTimersByTimeAsync(29_000)
    expect(wrapper.find('[data-testid=notification-unread-badge]').exists()).toBe(false)
    await vi.advanceTimersByTimeAsync(1_000)
    expect(wrapper.get('[role=status]').text()).toContain('News 1')
    wrapper.unmount()
    waitForNews.mockClear()
    await vi.advanceTimersByTimeAsync(60_000)
    expect(waitForNews).not.toHaveBeenCalled()
  })
})
