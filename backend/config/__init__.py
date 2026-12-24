"""Root config package exposing Celery app instance."""

from config.celery import app as celery_app

__all__ = ["celery_app"]
