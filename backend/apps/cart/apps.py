"""Django AppConfig for cart bounded context."""

from django.apps import AppConfig


class CartConfig(AppConfig):
    """Buyer shopping cart and guest-cart merge bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cart"
    label = "cart"
