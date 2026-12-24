import { onBeforeUnmount, watch, type Ref } from 'vue'

/**
 * Reusable Vue 3 IntersectionObserver composable for cursor-paginated Infinite Scroll.
 */
export function useIntersectionObserver(
  targetRef: Ref<HTMLElement | null>,
  onIntersect: () => void,
  options: IntersectionObserverInit = { rootMargin: '200px' },
): void {
  let observer: IntersectionObserver | null = null

  function disconnect(): void {
    if (observer) {
      observer.disconnect()
      observer = null
    }
  }

  watch(
    targetRef,
    (el) => {
      disconnect()
      if (!el || typeof IntersectionObserver === 'undefined') return
      observer = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          onIntersect()
        }
      }, options)
      observer.observe(el)
    },
    { immediate: true },
  )

  onBeforeUnmount(disconnect)
}
