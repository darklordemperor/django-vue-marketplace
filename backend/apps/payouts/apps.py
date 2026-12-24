"""Django AppConfig for the payouts & escrow double-entry ledger bounded context."""

from django.apps import AppConfig


class PayoutsConfig(AppConfig):
    """Configures marketplace commission, escrow, and seller payout settlements."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payouts"
    label = "payouts"
