"""Django AppConfig for the notifications & transactional outbox bounded context."""

from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """Configures transactional outbox and in-app notifications."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.notifications"
    label = "notifications"
