"""Celery tasks for seller CSV bulk catalog imports."""

from uuid import UUID

from celery import shared_task

from apps.catalog.container import CatalogContainer


@shared_task(name="catalog.process_csv_import_job")
def process_csv_import_job_task(job_id: str) -> None:
    """Import the rows of a saved job, continuing where an interrupted run stopped."""
    CatalogContainer.process_seller_csv_import_use_case().execute(UUID(job_id))


@shared_task(name="catalog.requeue_stalled_csv_imports")
def requeue_stalled_csv_imports_task() -> int:
    """Restart imports whose worker stopped or whose queue message was lost."""
    return CatalogContainer.requeue_stalled_csv_imports_use_case().execute()
