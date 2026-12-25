"""Celery application bootstrap for django-vue-marketplace."""

import os

from celery import Celery

import shared_kernel.infrastructure.observability  # noqa: F401  (connects the task log signals)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("marketplace")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
