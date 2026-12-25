<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getContainer } from '@/core/di/container'
import { t, tMessage } from '@/core/i18n'
import { useAuthStore } from '@/features/auth/presentation/stores/auth.store'
import type { NotificationItem } from '../../domain/entities/notification'
import { useLiveNotifications } from '../composables/useLiveNotifications'

const TOAST_MS = 8_000

const authStore = useAuthStore()
const router = useRouter()

const rootRef = ref<HTMLElement | null>(null)
const isOpen = ref(false)
const unreadCount = ref(0)
const items = ref<readonly NotificationItem[]>([])
const toast = ref<NotificationItem | null>(null)
/** The newest notification seen so far, or null before the first load. */
let newestSeen: string | null = null
let toastTimer: ReturnType<typeof setTimeout> | undefined

async function refreshFeed(): Promise<void> {
  if (!authStore.isAuthenticated) {
    unreadCount.value = 0
    items.value = []
    return
  }
  try {
    const { notificationRepository } = getContainer()
    const feed = await notificationRepository.getFeed()
    unreadCount.value = feed.unreadCount
    items.value = feed.items
    showToastForNews(feed.items[0])
  } catch {
    // Non-blocking background header feed
  }
}

function showToastForNews(newest: NotificationItem | undefined): void {
  const isNews = newestSeen !== null && newest && !newest.isRead && newest.createdAt > newestSeen
  newestSeen = newest?.createdAt ?? ''
  if (isNews && !isOpen.value) {
    toast.value = newest
    clearTimeout(toastTimer)
    toastTimer = setTimeout(() => (toast.value = null), TOAST_MS)
  }
}

async function toggleOpen(): Promise<void> {
  isOpen.value = !isOpen.value
  toast.value = null
  if (isOpen.value) {
    await refreshFeed()
  }
}

async function handleOpenItem(item: NotificationItem): Promise<void> {
  if (!item.isRead) {
    try {
      const { notificationRepository } = getContainer()
      await notificationRepository.markRead(item.id)
      unreadCount.value = Math.max(0, unreadCount.value - 1)
      items.value = items.value.map((n) => (n.id === item.id ? { ...n, isRead: true } : n))
    } catch {
      // ignore transient errors
    }
  }
  isOpen.value = false
  toast.value = null
  if (item.actionUrl) {
    await router.push(item.actionUrl)
  }
}

async function handleMarkAllRead(): Promise<void> {
  try {
    const { notificationRepository } = getContainer()
    await notificationRepository.markAllRead()
    unreadCount.value = 0
    items.value = items.value.map((n) => ({ ...n, isRead: true }))
  } catch {
    // ignore transient errors
  }
}

function handleOutsideClick(event: Event): void {
  if (!isOpen.value || !rootRef.value) return
  if (event.target instanceof Node && !rootRef.value.contains(event.target)) {
    isOpen.value = false
  }
}

const userId = computed(() => authStore.currentUser?.id)
watch(userId, () => {
  newestSeen = null
  toast.value = null
  void refreshFeed()
})
useLiveNotifications(userId, refreshFeed)

onMounted(() => {
  document.addEventListener('pointerdown', handleOutsideClick)
  void refreshFeed()
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handleOutsideClick)
  clearTimeout(toastTimer)
})
</script>

<template>
  <div v-if="authStore.isAuthenticated" ref="rootRef" class="relative shrink-0">
    <button
      type="button"
      :aria-label="t('Notifications')"
      :aria-expanded="isOpen"
      class="relative inline-flex size-8 items-center justify-center rounded-control border border-line-strong bg-surface-card text-ink-secondary transition hover:bg-surface-muted hover:text-ink-primary focus:outline-2 focus:outline-brand-600"
      @click="toggleOpen"
    >
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
        class="size-4"
      >
        <path
          fill-rule="evenodd"
          d="M10 2a6 6 0 0 0-6 6c0 1.887-.454 3.665-1.257 5.234a.75.75 0 0 0 .515 1.076 32.91 32.91 0 0 0 3.256.508 3.5 3.5 0 0 0 6.972 0 32.903 32.903 0 0 0 3.256-.508.75.75 0 0 0 .515-1.076A11.448 11.448 0 0 1 16 8a6 6 0 0 0-6-6ZM8.05 14.943a33.54 33.54 0 0 0 3.9 0 2 2 0 0 1-3.9 0Z"
          clip-rule="evenodd"
        />
      </svg>
      <span
        v-if="unreadCount > 0"
        data-testid="notification-unread-badge"
        class="absolute -top-1.5 -right-1.5 inline-flex min-w-4 items-center justify-center rounded-full bg-brand-600 px-1 py-0.5 font-mono text-[10px] leading-none font-bold tabular-nums text-ink-inverse"
      >
        {{ unreadCount }}
      </span>
    </button>

    <div
      v-if="isOpen"
      class="absolute right-0 z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-card border border-line-strong bg-surface-card p-3 shadow-card"
    >
      <div class="flex items-center justify-between border-b border-line-subtle pb-2">
        <span class="text-xs font-bold text-ink-primary">{{ t('Notifications') }}</span>
        <button
          v-if="unreadCount > 0"
          type="button"
          class="text-xs font-semibold text-brand-600 hover:underline"
          @click="handleMarkAllRead"
        >
          {{ t('Mark all as read') }}
        </button>
      </div>

      <div v-if="items.length === 0" class="py-6 text-center text-xs text-ink-secondary">
        {{ t('You are all caught up.') }}
      </div>

      <ul v-else class="mt-2 flex max-h-72 flex-col gap-1 overflow-y-auto">
        <li v-for="item in items" :key="item.id">
          <button
            type="button"
            :class="[
              'flex w-full flex-col gap-0.5 rounded-control px-2.5 py-2 text-left text-xs transition',
              item.isRead
                ? 'text-ink-secondary hover:bg-surface-muted'
                : 'bg-brand-50/40 font-medium text-ink-primary hover:bg-brand-50/70',
            ]"
            @click="handleOpenItem(item)"
          >
            <span class="font-semibold text-ink-primary">{{ tMessage(item.title) }}</span>
            <span class="line-clamp-2 text-ink-secondary">{{ tMessage(item.body) }}</span>
          </button>
        </li>
      </ul>
    </div>

    <div role="status" class="fixed right-4 bottom-4 z-50 w-80 max-w-[calc(100vw-2rem)]">
      <button
        v-if="toast"
        type="button"
        class="flex w-full flex-col gap-1 rounded-card border border-line-strong bg-surface-card p-4 text-left text-sm shadow-card transition hover:bg-surface-muted focus:outline-2 focus:outline-brand-600"
        @click="handleOpenItem(toast)"
      >
        <span class="font-semibold text-ink-primary">{{ tMessage(toast.title) }}</span>
        <span class="line-clamp-2 text-xs text-ink-secondary">{{ tMessage(toast.body) }}</span>
      </button>
    </div>
  </div>
</template>
