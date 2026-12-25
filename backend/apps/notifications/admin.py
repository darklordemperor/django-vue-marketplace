"""Django Admin registration for notification emails."""

from django.contrib import admin

from apps.notifications.infrastructure.persistence.models import NotificationEmailModel


@admin.register(NotificationEmailModel)
class NotificationEmailAdmin(admin.ModelAdmin):
    """Shows emails that could not be sent."""

    list_display = ("notification", "status", "attempts", "last_error", "created_at")
    list_filter = ("status",)
    list_select_related = ("notification",)
    raw_id_fields = ("notification",)
    readonly_fields = ("id", "created_at", "updated_at")
