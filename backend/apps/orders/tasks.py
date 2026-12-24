"""Celery task autodiscovery bridge (re-exports infrastructure Celery tasks)."""

from apps.orders.infrastructure.tasks import expire_overdue_orders_task

__all__ = ["expire_overdue_orders_task"]
