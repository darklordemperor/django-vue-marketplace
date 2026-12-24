import { beforeEach, describe, expect, it } from 'vitest'
import { initThemeFromPreference, useTheme } from './useTheme'

describe('useTheme (Anodized Studio Light/Dark Persistence & DOM Sync)', () => {
  beforeEach(() => {
    localStorage.clear()
    document.documentElement.dataset.theme = 'light'
  })

  it('initializes light by default and toggles between light and dark with persistence', () => {
    const initial = initThemeFromPreference()
    expect(initial).toBe('light')
    expect(document.documentElement.dataset.theme).toBe('light')

    const { theme, toggleTheme } = useTheme()
    toggleTheme()
    expect(theme.value).toBe('dark')
    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(localStorage.getItem('dvm_theme_mode')).toBe('dark')

    // Subsequent boot restores saved dark preference
    document.documentElement.dataset.theme = 'light'
    expect(initThemeFromPreference()).toBe('dark')
    expect(document.documentElement.dataset.theme).toBe('dark')
  })
})
