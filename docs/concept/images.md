# Product images

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## What happens if saving a product photo fails?

Dao chooses a primary image. The [media adapter](../../backend/apps/catalog/infrastructure/adapters/media_storage.py) accepts PNG, JPEG or WebP signatures up to 5 MiB. Header detection alone cannot establish that the whole image decodes. The file lives in local media and the catalog stores its path and display order. These stores have different rollback behavior.

```mermaid
flowchart TD
    A["Owner check"] --> B["Save file"] --> C["Write image record"]
```

[backend/apps/catalog/application/use_cases/manage_product_images.py · L35–43](../../backend/apps/catalog/application/use_cases/manage_product_images.py#L35-L43)

```python
product = self._catalog_repo.get_product_by_id(cmd.product_id)
if product is None:
    raise ProductNotFoundError()
product.ensure_owned_by(store.store_id)

if len(product.images) >= MAX_IMAGES_PER_PRODUCT:
    raise ValidationDomainError(
        f"A product can have at most {MAX_IMAGES_PER_PRODUCT} gallery images."
    )
```

The use case checks that the product exists and belongs to the approved shop before accepting the upload.

[backend/apps/catalog/application/use_cases/manage_product_images.py · L55–68](../../backend/apps/catalog/application/use_cases/manage_product_images.py#L55-L68)

```python
try:
    with self._uow:
        created = self._catalog_repo.add_product_image(
            product_id=product.id,
            file_path=stored.file_path,
            alt_text=alt_text,
            sort_order=sort_order,
            is_primary=is_primary,
            content_type=stored.content_type,
            byte_size=stored.byte_size,
        )
except Exception:
    self._media_storage.delete_file(stored.file_path)
    raise
```

The error path attempts to delete the file if recording metadata fails. A database rollback alone cannot undo a filesystem write.

## Failure and recovery

A crash can leave an orphan. For a broken image, check the media URL, local file and debug serving separately. Database-only backups omit the bytes.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave1`. Expect the suite to pass. Look for the temporary media directory and the storefront filter assertions.

Related · [Variant filters](../concept/filters.md)

---

Previous · [Infinite scroll](../architecture/infinite-scroll.md) · Next · [Editing a product](../concept/product-editing.md)
