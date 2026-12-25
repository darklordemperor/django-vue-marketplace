# Display and accessibility

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Why does the storefront remember a dark theme but reset a countdown?

Theme choice belongs to the browser. A deal timer belongs to a mounted component. Vue uses different lifetimes for the two values.

```mermaid
flowchart TD
    A["Stored preference"] --> B["Document theme"] --> C["Shared component colors"]
```

[frontend/src/core/theme/useTheme.ts · L17–26](../../frontend/src/core/theme/useTheme.ts#L17-L26)

```ts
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
```

A saved light or dark preference wins before system preference. The theme updates the document. [Currency](../../frontend/src/core/format/money.ts) uses Thai baht formatting in both languages.

The **ไทย / EN** button switches the interface text. A saved choice wins, then a Thai browser gets Thai and everyone else English. [Texts](../../frontend/src/core/i18n/th.ts) use the English sentence as the key: write `t('Add to Cart')` and the type check fails until a Thai version exists. The server always answers in English. `tMessage` translates its sentences and `tLabel` its status codes, and unknown ones are shown as they came. Product data and emails are not translated.

[frontend/src/features/catalog/presentation/composables/useCountdown.ts · L7–15](../../frontend/src/features/catalog/presentation/composables/useCountdown.ts#L7-L15)

```ts
onMounted(() => {
  timer = setInterval(() => {
    nowMs.value = Date.now()
  }, 1000)
})

onUnmounted(() => {
  if (timer !== null) clearInterval(timer)
})
```

The timer updates once per second and clears its interval on unmount. The remaining seconds are derived from the target time. The server still decides sale eligibility.

## Failure and recovery

Clock skew can leave a stale offer on screen. Check keyboard navigation, visible focus, narrow layouts and contrast in both modes separately. Component tests do not constitute an accessibility audit.

## How to check

From `frontend/`, run `npm run test:unit -- useTheme`. Expect the selected component or composable tests to pass.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Route loading and guards](../architecture/navigation.md) · Next · [Keyboard selection](../architecture/keyboard.md)
