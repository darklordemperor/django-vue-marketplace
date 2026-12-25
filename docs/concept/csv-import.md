# Seller CSV imports

[README](../../README.md#learning-guides) · [Walkthrough](../concepts.md#guide-index) · Marketplace

## Does completed mean that every row was accepted?

Dao uploads 30 products and one category is unknown. The import job records per-row outcomes so valid listings can still be used.

```mermaid
flowchart TD
    A["CSV upload"] --> B["Validate and save the job"] --> C["Worker imports each row"] --> D["Job summary"]
```

[backend/apps/catalog/presentation/views.py · L579–583](../../backend/apps/catalog/presentation/views.py#L579-L583)

```python
result = CatalogContainer.start_seller_csv_import_use_case().execute(
    actor_user_id=UUID(str(request.user.pk)),
    filename=filename,
    csv_text=csv_text,
)
```

The request only checks the file and saves the job. A worker does the import, and Seller Studio shows its progress. Local settings run the task inside the request, so no worker is needed there.

[backend/apps/catalog/application/use_cases/csv_and_flash_sales.py · L241–265](../../backend/apps/catalog/application/use_cases/csv_and_flash_sales.py#L241-L265)

```python
def _process_next_row(
    self, job_id: UUID, rows: list[dict[str, str]], categories: dict[str, UUID]
) -> bool:
    with self._uow:
        job = self._import_repo.lock_job(job_id)
        if job is None or job.is_finished:
            return False
        index = job.processed_rows
        if index >= len(rows):
            status = "failed" if job.imported_count == 0 else "completed"
            self._import_repo.finish_job(job_id=job_id, status=status)
            return False
        error = self._import_row(rows[index], job.actor_user_id, categories)
        self._import_repo.record_row(
            job_id=job_id,
            error=None
            if error is None
            else CsvRowError(
                # The header is row 1
                row_number=index + 2,
                sku_code=_sku_code(rows[index]),
                error=error,
            ),
        )
        return True
```

Each product is saved together with the job’s progress. If the worker stops, the next run continues at the following row and nothing is imported twice. Row errors are collected, so a mixed batch can finish as completed. Empty files and batches over 200 data rows fail earlier.

## Failure and recovery

A job that stops moving is queued again by a sweep every minute. Inspect the errors and imported count before submitting corrected rows. Replaying a whole file can collide with existing codes. Product and shipment exports are separate CSV downloads.

## How to check

From `backend/` with [isolated test services](../infrastructure/local-environment.md), run `uv run pytest tests/wave5`. Expect the suite to pass. Inspect the task-specific assertions for imports, commissions, disputes and sale limits.

Related · [Flash sale quotas](../concept/flash-sales.md)

---

Previous · [Editing a product](../concept/product-editing.md) · Next · [Wishlist restock alerts](../concept/wishlist.md)
