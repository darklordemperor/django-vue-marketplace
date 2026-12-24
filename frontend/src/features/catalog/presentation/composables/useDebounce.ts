import { onScopeDispose, ref, watch, type Ref } from 'vue'

/**
 * Idiomatic Vue 3 composable returning a debounced mirror of a reactive source Ref.
 */
export function useDebouncedRef<T>(source: Ref<T>, delayMs = 300): Ref<T> {
  const debounced = ref(source.value) as Ref<T>
  let timer: ReturnType<typeof setTimeout> | null = null

  function clearTimer(): void {
    if (timer !== null) {
      clearTimeout(timer)
      timer = null
    }
  }

  watch(source, (nextVal) => {
    clearTimer()
    timer = setTimeout(() => {
      debounced.value = nextVal
    }, delayMs)
  })

  onScopeDispose(clearTimer)
  return debounced
}
