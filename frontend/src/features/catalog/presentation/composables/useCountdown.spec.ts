import { describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'
import { mount } from '@vue/test-utils'
import { useCountdown } from './useCountdown'

describe('useCountdown', () => {
  it('formats remaining HH:MM:SS and ticks down every second', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-24T10:00:00Z'))

    const TestComp = defineComponent({
      setup() {
        const target = ref<string | null>('2026-12-24T11:02:05Z')
        return useCountdown(target)
      },
      template: '<span>{{ formatted }}</span>',
    })

    const wrapper = mount(TestComp)
    expect(wrapper.text()).toBe('01:02:05')

    vi.advanceTimersByTime(5000)
    await wrapper.vm.$nextTick()
    expect(wrapper.text()).toBe('01:02:00')

    wrapper.unmount()
    vi.useRealTimers()
  })
})
