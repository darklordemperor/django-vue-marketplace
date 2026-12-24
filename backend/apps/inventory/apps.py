"""Django AppConfig for inventory bounded context."""

from django.apps import AppConfig


class InventoryConfig(AppConfig):
    """Inventory stock locking and immutable movement ledger bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.inventory"
    label = "inventory"
