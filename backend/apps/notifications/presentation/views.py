"""DRF serializers and APIViews for in-app notifications."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.notifications.container import NotificationsContainer


class NotificationResponseSerializer(serializers.Serializer):
    """Wire representation of a single in-app notification."""

    id = serializers.UUIDField(read_only=True)
    category = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    body = serializers.CharField(read_only=True)
    action_url = serializers.CharField(read_only=True)
    is_read = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class NotificationFeedResponseSerializer(serializers.Serializer):
    """Wire representation of GET /api/v1/notifications/."""

    unread_count = serializers.IntegerField(read_only=True)
    items = NotificationResponseSerializer(many=True, read_only=True)


class MarkAllReadResponseSerializer(serializers.Serializer):
    """Wire representation of POST /api/v1/notifications/read-all/."""

    marked_count = serializers.IntegerField(read_only=True)


class NotificationFeedAPIView(APIView):
    """GET /api/v1/notifications/ — Fetch unread count and latest notifications."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Notifications"],
        summary="List recent in-app notifications and unread count",
        responses={200: NotificationFeedResponseSerializer},
    )
    def get(self, request: Request) -> Response:
        feed = NotificationsContainer.list_user_notifications_query().execute(
            UUID(str(request.user.pk))
        )
        return Response(
            NotificationFeedResponseSerializer(feed).data,
            status=status.HTTP_200_OK,
        )


class MarkNotificationReadAPIView(APIView):
    """POST /api/v1/notifications/<notification_id>/read/ — Mark one notification read."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Notifications"],
        summary="Mark a single notification as read",
        request=None,
        responses={204: None},
    )
    def post(self, request: Request, notification_id: UUID) -> Response:
        NotificationsContainer.mark_notification_read_use_case().execute(
            user_id=UUID(str(request.user.pk)),
            notification_id=notification_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MarkAllNotificationsReadAPIView(APIView):
    """POST /api/v1/notifications/read-all/ — Mark all notifications read."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Notifications"],
        summary="Mark all unread notifications as read",
        request=None,
        responses={200: MarkAllReadResponseSerializer},
    )
    def post(self, request: Request) -> Response:
        count = NotificationsContainer.mark_all_notifications_read_use_case().execute(
            UUID(str(request.user.pk))
        )
        return Response({"marked_count": count}, status=status.HTTP_200_OK)
