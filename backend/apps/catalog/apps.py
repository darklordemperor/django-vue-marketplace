"""Django AppConfig for catalog bounded context."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Product catalog, categories, and JSONB SKU variants bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
    label = "catalog"
