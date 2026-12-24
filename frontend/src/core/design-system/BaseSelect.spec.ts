import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BaseSelect from './BaseSelect.vue'

const OPTIONS = [
  { value: '', label: 'All Categories' },
  { value: 'audio-hi-fi', label: 'Audio & Hi-Fi' },
  { value: 'monitors-displays', label: 'Monitors & Displays' },
]

describe('BaseSelect (Themed Custom Dropdown Listbox)', () => {
  it('opens custom listbox, selects an option, emits update:modelValue, and closes on Escape', async () => {
    const wrapper = mount(BaseSelect, {
      props: {
        id: 'cat-filter',
        modelValue: '',
        ariaLabel: 'Filter by category',
        options: OPTIONS,
      },
    })

    // Must NOT use an unstyled native OS <select>
    expect(wrapper.find('select').exists()).toBe(false)
    expect(wrapper.text()).toContain('All Categories')

    const trigger = wrapper.get('button[aria-haspopup="listbox"]')
    await trigger.trigger('click')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(true)

    const optionButtons = wrapper.findAll('[role="option"]')
    expect(optionButtons).toHaveLength(3)

    await optionButtons[1]!.trigger('click')
    expect(wrapper.emitted('update:modelValue')?.[0]).toEqual(['audio-hi-fi'])
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)

    // Re-open and close via Escape key
    await trigger.trigger('click')
    expect(wrapper.find('[role="listbox"]').exists()).toBe(true)
    await trigger.trigger('keydown', { key: 'Escape' })
    expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  })
})
