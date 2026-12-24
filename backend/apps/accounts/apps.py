"""Django AppConfig for accounts bounded context."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Accounts & identity bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
