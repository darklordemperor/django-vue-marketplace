import { readonly, ref } from 'vue'

export type ThemeMode = 'light' | 'dark'

const THEME_STORAGE_KEY = 'dvm_theme_mode'

const activeTheme = ref<ThemeMode>('light')

function applyThemeToDom(mode: ThemeMode): void {
  if (typeof document !== 'undefined') {
    document.documentElement.dataset.theme = mode
  }
}

export function initThemeFromPreference(): ThemeMode {
  let resolved: ThemeMode = 'light'
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') {
      resolved = saved
    } else if (
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-color-scheme: dark)').matches
    ) {
      resolved = 'dark'
    }
  } catch {
    resolved = 'light'
  }
  activeTheme.value = resolved
  applyThemeToDom(resolved)
  return resolved
}

export function useTheme() {
  function setTheme(mode: ThemeMode): void {
    activeTheme.value = mode
    applyThemeToDom(mode)
    try {
      localStorage.setItem(THEME_STORAGE_KEY, mode)
    } catch {
      // Ignore storage quota errors
    }
  }

  function toggleTheme(): void {
    setTheme(activeTheme.value === 'light' ? 'dark' : 'light')
  }

  return {
    theme: readonly(activeTheme),
    setTheme,
    toggleTheme,
  }
}
