"""Celery task bridge for asynchronous seller CSV bulk catalog imports."""

from uuid import UUID

from celery import shared_task

from apps.catalog.container import CatalogContainer


@shared_task(name="catalog.process_csv_import_job")
def process_csv_import_job_task(
    *,
    actor_user_id: str,
    filename: str,
    csv_text: str,
) -> dict[str, int | str]:
    """Executes bulk seller CSV validation & import via CatalogContainer."""
    result = CatalogContainer.bulk_import_seller_csv_use_case().execute(
        actor_user_id=UUID(actor_user_id),
        filename=filename,
        csv_text=csv_text,
    )
    return {
        "job_id": str(result.id),
        "status": result.status,
        "imported_count": result.imported_count,
        "failed_count": result.failed_count,
    }
