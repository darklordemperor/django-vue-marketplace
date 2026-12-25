"""Celery adapter starting CSV imports in a background worker."""

from uuid import UUID

from shared_kernel.infrastructure.task_queue import enqueue_or_leave_for_sweeper


class CeleryCsvImportQueue:
    """CsvImportQueuePort backed by Celery."""

    def queue_import(self, job_id: UUID) -> None:
        from apps.catalog.tasks import process_csv_import_job_task

        enqueue_or_leave_for_sweeper(process_csv_import_job_task, str(job_id))
