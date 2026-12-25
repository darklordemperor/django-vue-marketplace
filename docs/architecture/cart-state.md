# Shared cart state

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Architecture

## Why does the header count change on another page?

The cart badge and checkout share a Pinia store. A reactive reference holds the current cart. Derived values update when the reference changes.

```mermaid
flowchart TD
    A["Quantity edit"] --> B["Replace cart view"] --> C["Recompute badge and totals"]
```

[frontend/src/features/cart/presentation/stores/cart.store.ts · L8–19](../../frontend/src/features/cart/presentation/stores/cart.store.ts#L8-L19)

```ts
export const useCartStore = defineStore('cart', () => {
  const cartView = ref<CartView>(EMPTY_CART_VIEW)
  const isLoading = ref(false)
  // Until then an empty cart only means that nobody has asked the server yet
  const hasLoaded = ref(false)
  const errorMessage = ref<string | null>(null)

  const totalItems = computed(() => cartView.value.totalItems)
  const subtotalSatang = computed(() => cartView.value.subtotalSatang)
  const shippingFeeSatang = computed(() => cartView.value.shippingFeeSatang)
  const totalSatang = computed(() => cartView.value.totalSatang)
  const vendorGroups = computed(() => cartView.value.vendorGroups)
```

The store computes quantity, subtotal and store groups from one cart view. It tracks loading and error feedback separately. The cart page shows its skeleton until `hasLoaded` is true, so it never says "empty" too early.

[frontend/src/features/orders/presentation/pages/CheckoutPage.vue · L122–133](../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue#L122-L133)

```ts
const created = await placeOrderUseCase.execute({
  recipientName: recipientName.value,
  phone: phone.value,
  addressLine: addressLine.value,
  province: province.value,
  postalCode: postalCode.value,
  idempotencyKey: idempotencyKey.value,
  couponCode: appliedPreview.value?.couponCode,
  expectedTotalSatang: payableTotalSatang.value,
})
cartStore.resetLocalState()
await router.push(`/orders/${created.id}`)
```

Only a resolved order request triggers the local reset and navigation. The database cart is cleared separately by the backend.

## Failure and recovery

A lost response can leave a stale badge. Reload the cart and orders before submitting again. Store tests check UI state with substitutes, so they cannot prove a database commit.

## How to check

From `frontend/`, run `npm run test:unit -- cart.store`. Expect the selected component or composable tests to pass.

Related · [Frontend structure](../architecture/frontend-structure.md)

---

Previous · [Guest cart and sign-in](../concept/cart.md) · Next · [Saved addresses](../concept/addresses.md)
