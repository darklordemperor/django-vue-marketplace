"""Django AppConfig for the admin history."""

from django.apps import AppConfig


class AuditConfig(AppConfig):
    """Keeps an append-only history of what admins did."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.audit"
    label = "audit"
