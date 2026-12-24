"""Django AppConfig for payments bounded context."""

from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    """Idempotent payment settlement and order refund bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payments"
    label = "payments"
