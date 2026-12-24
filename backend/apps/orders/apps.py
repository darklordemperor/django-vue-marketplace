"""Django AppConfig for orders bounded context."""

from django.apps import AppConfig


class OrdersConfig(AppConfig):
    """Multi-vendor checkout, order splitting, and fulfillment bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.orders"
    label = "orders"
