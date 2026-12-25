# Saved addresses

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Can editing a saved address change a parcel already ordered?

Mali selects an address and edits the phone number for this purchase. A snapshot copies the shipping details into the order so later address edits do not rewrite it.

```mermaid
flowchart TD
    A["Address book"] --> B["Editable form"] --> C["Order copy"]
```

[frontend/src/features/orders/presentation/pages/CheckoutPage.vue · L109–119](../../frontend/src/features/orders/presentation/pages/CheckoutPage.vue#L109-L119)

```ts
await addressRepository
  .createAddress({
    label: addressLabel.value.trim() || 'Home',
    recipientName: recipientName.value,
    phone: phone.value,
    addressLine: addressLine.value,
    province: province.value,
    postalCode: postalCode.value,
    isDefault: savedAddresses.value.length === 0,
  })
  .catch(() => {})
```

Saving to the address book is a separate optional request. Its error is swallowed here, so checkout can continue without a saved entry.

[backend/apps/orders/application/use_cases/place_order.py · L64–70](../../backend/apps/orders/application/use_cases/place_order.py#L64-L70)

```python
address = ShippingAddressSnapshot(
    recipient_name=cmd.recipient_name.strip(),
    phone=cmd.phone.strip(),
    address_line=cmd.address_line.strip(),
    province=cmd.province.strip(),
    postal_code=cmd.postal_code.strip(),
)
```

The server trims the submitted fields and builds the shipping snapshot before the transaction. The order receives the submitted values.

## Failure and recovery

A failed order can leave a saved address behind. Inspect the order itself for delivery details and keep personal fields out of screenshots.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave2`. Expect the suite to pass. Follow the two-store example through addresses, coupons, a partial cancellation and review eligibility.

Related · [Coupon allocation](../concept/coupons.md)

---

Previous · [Shared cart state](../architecture/cart-state.md) · Next · [Shop details and shipping fees](shipping.md)
