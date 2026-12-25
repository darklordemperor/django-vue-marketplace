import { onBeforeUnmount, onMounted, watch, type Ref } from 'vue'
import { getContainer } from '@/core/di/container'

const RETRY_MS = 30_000

/**
 * Calls `onNews` when the user has something new, right away where the server can push.
 *
 * Where it can't (local development, or the live service is down) this checks every half
 * minute instead. A hidden tab stops listening and catches up when it is shown again.
 */
export function useLiveNotifications(
  userId: Readonly<Ref<string | undefined>>,
  onNews: () => Promise<void>,
): void {
  let stopCurrent: AbortController | null = null

  async function run(signal: AbortSignal): Promise<void> {
    while (!signal.aborted) {
      const { notificationRepository } = getContainer()
      const wasLive = await notificationRepository
        .waitForNews(() => void onNews(), signal)
        .catch(() => false)
      if (signal.aborted) return
      if (!wasLive) await onNews()
      // After a normal end, such as an expired token, connect again soon. The random part
      // keeps all browsers from coming back in the same moment when the server restarts.
      await pause(wasLive ? Math.random() * 3_000 : RETRY_MS, signal)
    }
  }

  function restart(): void {
    stopCurrent?.abort()
    stopCurrent = null
    if (userId.value && document.visibilityState === 'visible') {
      stopCurrent = new AbortController()
      void run(stopCurrent.signal)
    }
  }

  watch(userId, restart)
  onMounted(() => {
    document.addEventListener('visibilitychange', restart)
    restart()
  })
  onBeforeUnmount(() => {
    document.removeEventListener('visibilitychange', restart)
    stopCurrent?.abort()
  })
}

function pause(ms: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve) => {
    const timer = setTimeout(resolve, ms)
    signal.addEventListener('abort', () => {
      clearTimeout(timer)
      resolve()
    })
  })
}
