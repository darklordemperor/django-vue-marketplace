"""URL routing for /api/v1/notifications/."""

from django.urls import path

from apps.notifications.presentation.live import notification_stream
from apps.notifications.presentation.views import (
    MarkAllNotificationsReadAPIView,
    MarkNotificationReadAPIView,
    NotificationFeedAPIView,
)

urlpatterns = [
    path("", NotificationFeedAPIView.as_view(), name="notifications-feed"),
    path("stream/", notification_stream, name="notifications-stream"),
    path("read-all/", MarkAllNotificationsReadAPIView.as_view(), name="notifications-read-all"),
    path(
        "<uuid:notification_id>/read/",
        MarkNotificationReadAPIView.as_view(),
        name="notifications-mark-read",
    ),
]
