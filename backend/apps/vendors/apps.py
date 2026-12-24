"""Django AppConfig for vendors bounded context."""

from django.apps import AppConfig


class VendorsConfig(AppConfig):
    """Vendor store onboarding and approval bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.vendors"
    label = "vendors"
