import { computed, onMounted, onUnmounted, ref, type Ref } from 'vue'

export function useCountdown(targetIso: Ref<string | null>) {
  const nowMs = ref(Date.now())
  let timer: ReturnType<typeof setInterval> | null = null

  onMounted(() => {
    timer = setInterval(() => {
      nowMs.value = Date.now()
    }, 1000)
  })

  onUnmounted(() => {
    if (timer !== null) clearInterval(timer)
  })

  const remainingSeconds = computed(() => {
    if (!targetIso.value) return 0
    const diff = Math.floor((new Date(targetIso.value).getTime() - nowMs.value) / 1000)
    return Math.max(0, diff)
  })

  const formatted = computed(() => {
    const total = remainingSeconds.value
    const hrs = Math.floor(total / 3600)
    const mins = Math.floor((total % 3600) / 60)
    const secs = total % 60
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${pad(hrs)}:${pad(mins)}:${pad(secs)}`
  })

  return { remainingSeconds, formatted }
}
