import { readonly, ref } from 'vue'
import { serverMessages, statusLabels, th } from './th'

export type Locale = 'en' | 'th'

/** The English text is the key, so a text without a Thai translation fails the type check. */
export type MessageKey = keyof typeof th

type MessageParams = Record<string, string | number | null | undefined>

const LOCALE_STORAGE_KEY = 'dvm_locale'

const activeLocale = ref<Locale>('en')

function applyLocaleToDom(locale: Locale): void {
  if (typeof document !== 'undefined') {
    document.documentElement.lang = locale
  }
}

export function initLocaleFromPreference(): Locale {
  let resolved: Locale = 'en'
  try {
    const saved = localStorage.getItem(LOCALE_STORAGE_KEY)
    if (saved === 'en' || saved === 'th') {
      resolved = saved
    } else if (typeof navigator !== 'undefined' && navigator.language.startsWith('th')) {
      resolved = 'th'
    }
  } catch {
    resolved = 'en'
  }
  activeLocale.value = resolved
  applyLocaleToDom(resolved)
  return resolved
}

export function useLocale() {
  function setLocale(locale: Locale): void {
    activeLocale.value = locale
    applyLocaleToDom(locale)
    try {
      localStorage.setItem(LOCALE_STORAGE_KEY, locale)
    } catch {
      // Ignore storage quota errors
    }
  }

  function toggleLocale(): void {
    setLocale(activeLocale.value === 'en' ? 'th' : 'en')
  }

  return {
    locale: readonly(activeLocale),
    setLocale,
    toggleLocale,
  }
}

function fill(template: string, params: MessageParams): string {
  return template.replace(/\{(\w+)\}/g, (placeholder, name: string) =>
    name in params ? String(params[name] ?? '') : placeholder,
  )
}

/** Interface text in the active language. */
export function t(key: MessageKey, params: MessageParams = {}): string {
  return fill(activeLocale.value === 'th' ? th[key] : key, params)
}

/** A status, role or type code from the API, such as `pending_payment`. */
export function tLabel(code: string | null | undefined): string {
  if (!code) return ''
  const translated = activeLocale.value === 'th' ? statusLabels[code] : undefined
  return translated ?? code.replaceAll('_', ' ')
}

interface MessagePattern {
  regex: RegExp
  names: readonly string[]
  translation: string
}

let messagePatterns: readonly MessagePattern[] | null = null

function getMessagePatterns(): readonly MessagePattern[] {
  messagePatterns ??= Object.entries(serverMessages)
    .filter(([english]) => english.includes('{'))
    .map(([english, translation]) => {
      const names: string[] = []
      const source = english
        .split(/(\{\w+\})/)
        .map((part) => {
          if (!/^\{\w+\}$/.test(part)) return part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
          names.push(part.slice(1, -1))
          return '(.+?)'
        })
        .join('')
      return { regex: new RegExp(`^${source}$`, 's'), names, translation }
    })
  return messagePatterns
}

/** A sentence written by the server. One we don't know is shown as it came. */
export function tMessage(message: string): string
export function tMessage(message: string | null | undefined): string | null | undefined
export function tMessage(message: string | null | undefined): string | null | undefined {
  if (!message || activeLocale.value === 'en') return message
  const exact = serverMessages[message] ?? (th as Record<string, string>)[message]
  if (exact) return exact
  for (const { regex, names, translation } of getMessagePatterns()) {
    const match = regex.exec(message)
    if (match) {
      const params = Object.fromEntries(
        names.map((name, i) => {
          const value = match[i + 1] ?? ''
          return [name, name.toLowerCase().includes('status') ? tLabel(value) : value]
        }),
      )
      return fill(translation, params)
    }
  }
  return message
}

export function formatDateTime(value: string | Date): string {
  return new Date(value).toLocaleString(activeLocale.value === 'th' ? 'th-TH' : undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function formatDate(value: string | Date): string {
  return new Date(value).toLocaleDateString(activeLocale.value === 'th' ? 'th-TH' : undefined)
}
