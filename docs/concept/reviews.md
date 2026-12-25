# Verified purchase reviews

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Why can’t a buyer review an item that has shipped?

Mali received tracking details yesterday. A verified review requires a delivered shipment containing a SKU of the product. Dispatch alone is insufficient.

```mermaid
flowchart TD
    A["Review form"] --> B["Validate text and rating"] --> C["Prove delivery"] --> D["Check duplicate"]
```

[backend/apps/reviews/application/use_cases/reviews.py · L37–44](../../backend/apps/reviews/application/use_cases/reviews.py#L37-L44)

```python
if cmd.rating < 1 or cmd.rating > 5:
    raise ValidationDomainError("Rating must be an integer between 1 and 5.")
cleaned_title = cmd.title.strip()
cleaned_comment = cmd.comment.strip()
if len(cleaned_title) < 2 or len(cleaned_title) > 140:
    raise ValidationDomainError("Review title must be 2-140 characters.")
if len(cleaned_comment) < 5 or len(cleaned_comment) > 2000:
    raise ValidationDomainError("Review comment must be 5-2000 characters.")
```

The use case accepts ratings from 1 to 5 and checks trimmed title and comment lengths before looking up the purchase.

[backend/apps/reviews/application/use_cases/reviews.py · L46–58](../../backend/apps/reviews/application/use_cases/reviews.py#L46-L58)

```python
sub_order_id = self._purchase_port.find_delivered_sub_order_for_product(
    buyer_user_id=cmd.buyer_user_id,
    product_id=cmd.product_id,
)
if sub_order_id is None:
    raise ReviewNotEligibleError()

with self._uow:
    if self._review_repo.exists_for_buyer_and_product(
        buyer_user_id=cmd.buyer_user_id,
        product_id=cmd.product_id,
    ):
        raise DuplicateReviewError()
```

Eligibility depends on the buyer and product. The duplicate check also uses the product, so a second variant does not grant a second review.

## Failure and recovery

Confirm delivery and the signed-in buyer first. Reposting an existing review can trigger a conflict. The public summary can be read without purchasing.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave2`. Expect the suite to pass. Follow the two-store example through addresses, coupons, a partial cancellation and review eligibility.

Related · [Saved addresses](../concept/addresses.md)

---

Previous · [Cancellation and refunds](../concept/refunds.md) · Next · [Returns and disputes](../concept/disputes.md)
