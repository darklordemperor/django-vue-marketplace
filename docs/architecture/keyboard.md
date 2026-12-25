# Keyboard selection

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## How can Mali choose an option without a mouse?

The custom select keeps a highlighted row separate from the chosen value. This allows a shopper to inspect options and close the list without changing a filter.

```mermaid
flowchart TD
    A["Arrow opens list"] --> B["Move highlight"] --> C["Enter selects value"]
```

[frontend/src/core/design-system/BaseSelect.vue · L78–87](../../frontend/src/core/design-system/BaseSelect.vue#L78-L87)

```ts
if (event.key === 'ArrowDown') {
  event.preventDefault()
  if (!isOpen.value) {
    isOpen.value = true
    syncActiveIndex()
  } else if (props.options.length > 0) {
    activeIndex.value = (activeIndex.value + 1) % props.options.length
  }
  return
}
```

Down opens the menu at the current value. A subsequent press wraps to the first option when it reaches the end.

[frontend/src/core/design-system/BaseSelect.vue · L100–106](../../frontend/src/core/design-system/BaseSelect.vue#L100-L106)

```ts
if ((event.key === 'Enter' || event.key === ' ') && isOpen.value) {
  event.preventDefault()
  const candidate = props.options[activeIndex.value]
  if (candidate) {
    chooseOption(candidate.value)
  }
}
```

Enter or Space commits an available candidate. Escape closes the menu. The trigger exposes its expanded state and the list exposes the selected value.

## Failure and recovery

A missing label or lost focus can still make a working control hard to use. Tab to a filter, open it, press Escape and confirm the original choice remains. Repeat on a narrow viewport.

## How to check

From `frontend/`, run `npm run test:unit -- BaseSelect`. Expect the selected component or composable tests to pass.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Display and accessibility](../architecture/display.md) · Next · [REST API reference](../api/api-reference.md)
