"""Django AppConfig for the reviews bounded context."""

from django.apps import AppConfig


class ReviewsConfig(AppConfig):
    """Configures the verified buyer reviews bounded context."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.reviews"
    label = "reviews"
